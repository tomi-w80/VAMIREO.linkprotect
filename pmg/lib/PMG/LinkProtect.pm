package PMG::LinkProtect;

# Replaces links in a mail by addresses of the own VAMIREO.linkprotect portal.
# On any problem links become inert; the original is never passed on as a link.

use strict;
use warnings;
use Encode ();
use HTTP::Tiny;
use JSON::PP ();
use MIME::Body;
use MIME::Decoder;
use MIME::Entity;
use MIME::Parser;
use Time::HiRes ();
use URI::_idna;

use PMG::LinkProtect::Rewrite;

our $CONFIG = '/etc/pmg/linkprotect.json';
our $DOWN = '/run/pmg-smtp-filter/linkprotect-down';

my $MAX_URLS = 1000;   # per mail; the rest becomes inert
my $BATCH = 200;       # as accepted by the server
my $BATCH_BYTES = 400_000;
my $MAX_URL = 8192;
my $TIMEOUT = 5;       # seconds per request
my $BUDGET = 15;       # seconds per mail
my $PAUSE = 60;        # seconds without attempts after a failure

sub config {
    my ($path) = @_;
    $path //= $CONFIG;
    open(my $fh, '<', $path) or die "Konfiguration $path nicht lesbar\n";
    my $cfg = eval { JSON::PP::decode_json(do { local $/; <$fh> }) };
    close $fh;
    die "Konfiguration $path ist kein gueltiges JSON\n" if ref($cfg) ne 'HASH';
    my ($base) = ($cfg->{public_url} // '') =~ m{\A(https://[a-z0-9][a-z0-9.-]*(?::[0-9]{1,5})?)/?\z};
    my ($key) = ($cfg->{gateway_key} // '') =~ /\A([0-9a-f]{64})\z/;
    die "public_url fehlt oder ist keine https-Adresse\n" if !defined $base;
    die "gateway_key fehlt oder ist ungueltig\n" if !defined $key;
    my ($ca) = ($cfg->{ca_file} // '') =~ m{\A(/[\w./-]+)\z};
    die "ca_file ist kein absoluter Pfad\n" if $cfg->{ca_file} && !defined $ca;
    my $images = $cfg->{remote_images} // JSON::PP::true;
    die "remote_images ist weder true noch false\n" if !JSON::PP::is_bool($images);
    return { public_url => $base, gateway_key => $key, ca_file => $ca, remote_images => $images ? 1 : 0 };
}

# Percent-encodes what the server does not accept literally. undef = not supported.
sub ascii_url {
    my ($url) = @_;
    my ($scheme, $host, $rest) = $url =~ m{\A(https?)://([^/?#]*)(.*)\z}s or return undef;
    if ($host =~ /[^\x21-\x7e]/) {
        $host = eval { URI::_idna::encode($host) } // return undef;
    }
    $rest =~ s{([^\x21-\x7e]|[<>"`\\])}{join '', map { sprintf '%%%02X', $_ } unpack 'C*', Encode::encode('UTF-8', $1)}ge;
    $url = "$scheme://$host$rest";
    return length($url) <= $MAX_URL && $url !~ /[^\x21-\x7e]/ ? $url : undef;
}

# HTTP::Tiny's own timeout does not cover a TLS server that accepts and stays silent.
sub with_deadline {
    my ($seconds, $code) = @_;
    my $begin = time();
    my $outer = alarm(0);
    my $result = eval {
        local $SIG{ALRM} = sub { die "Zeitgrenze\n" };
        alarm($seconds);
        my $value = $code->();
        alarm(0);
        $value;
    };
    alarm(0);
    if ($outer) { # give a running timer of the caller its remaining time back
        my $left = $outer - (time() - $begin);
        alarm($left > 0 ? $left : 1);
    }
    return $result;
}

# Returns ({ url => portal address }, error text). Missing entries have to become inert.
sub register {
    my ($cfg, @urls) = @_;
    my (%result, %ascii);
    for my $url (@urls) {
        last if keys(%ascii) >= $MAX_URLS;
        my $ascii = ascii_url($url);
        push @{ $ascii{$ascii} }, $url if defined $ascii;
    }
    my @todo = sort keys %ascii;
    return (\%result, undef) if !@todo;

    if (my @stat = stat($DOWN)) {
        my $age = time() - $stat[9];
        return (\%result, 'Server war eben nicht erreichbar') if $age >= 0 && $age < $PAUSE;
    }
    my $http = HTTP::Tiny->new(
        agent => 'vamireo-linkprotect-gateway',
        verify_SSL => 1,
        timeout => $TIMEOUT,
        max_redirect => 0,
        max_size => 2_000_000,
        # No proxy from the environment.
        proxy => undef,
        http_proxy => undef,
        https_proxy => undef,
        $cfg->{ca_file} ? (SSL_options => { SSL_ca_file => $cfg->{ca_file} }) : (),
    );
    my $portal = qr{\A(\Q$cfg->{public_url}\E/link#token=[0-9a-f]{48}\.[0-9a-f]{64})\z};
    my $begin = Time::HiRes::time();
    while (@todo) {
        my ($size, @batch) = (0);
        while (@todo && @batch < $BATCH && $size + length($todo[0]) < $BATCH_BYTES) {
            $size += length($todo[0]) + 4;
            push @batch, shift @todo;
        }
        my $error;
        if (Time::HiRes::time() - $begin > $BUDGET) {
            $error = 'Zeitgrenze erreicht';
        } else {
            my $res = with_deadline($TIMEOUT, sub {
                $http->post("$cfg->{public_url}/api/gateway/links", {
                    headers => {
                        'Content-Type' => 'application/json',
                        Authorization => "Bearer $cfg->{gateway_key}",
                    },
                    content => JSON::PP::encode_json({ urls => \@batch }),
                });
            });
            my $links = $res && ($res->{status} // 0) == 201
                ? eval { JSON::PP::decode_json($res->{content})->{links} }
                : undef;
            if (ref($links) eq 'ARRAY' && @$links == @batch) {
                for my $i (0 .. $#batch) {
                    next if ($links->[$i] // '') !~ $portal;
                    my $address = $1;
                    $result{$_} = $address for @{ $ascii{ $batch[$i] } };
                }
            } else {
                my $status = $res ? $res->{status} : 599;
                $error = $status == 599 ? 'keine Verbindung' : "Antwort $status";
                if (open(my $fh, '>', $DOWN)) { close $fh }
            }
        }
        return (\%result, $error) if defined $error;
    }
    return (\%result, undef);
}

# ---------------------------------------------------------------- mail parts

sub kind_of {
    my ($entity) = @_;
    my $type = lc($entity->head->mime_type // 'text/plain');
    return 'html' if $type =~ m{^(?:text/(?:x-amp-)?html|application/xhtml\+xml)$};
    return 'message' if $type =~ m{^message/(?:rfc822|global)$};
    # Calendar, contact and table files are data; see the manual for this limit.
    return undef if $type !~ m{^text/} || $type =~ m{^text/(?:calendar|csv|css|(?:x-)?vcard|directory|xml)$};
    return 'plain';
}

# The current content, decoded. PMG keeps received bodies in their transfer encoding;
# a body replaced by an earlier action (disclaimer) is already decoded.
sub raw_body {
    my ($entity) = @_;
    my $body = $entity->bodyhandle or return undef;
    my $in = $body->open('r') or die "Mailteil nicht lesbar\n";
    my $raw = '';
    my $decoder = $body->is_encoded ? MIME::Decoder->new($entity->head->mime_encoding) : undef;
    if ($decoder) {
        open(my $out, '>', \$raw) or die "Mailteil nicht lesbar\n";
        binmode $out;
        $decoder->decode($in, $out) or die "Mailteil nicht dekodierbar\n";
        close $out;
    } else {
        my $buffer;
        $raw .= $buffer while $in->read($buffer, 65536);
    }
    $in->close;
    return $raw;
}

my $NOT_ASCII = qr/^(?:utf-?(?:16|32|7)|ucs|iso-10646|cp037|cp1026|ebcdic|x?-?ibm|unicodefffe)/i;

# Returns (text, encoder name for the result). Undecodable bytes never end the protection.
sub decode_text {
    my ($raw, $charset) = @_;
    return (Encode::decode('UTF-16', $raw), undef) if $raw =~ /^(?:\xFE\xFF|\xFF\xFE)/;
    $charset = 'utf-8' if !defined $charset || $charset eq '' || $charset =~ /^(?:us-)?ascii$/i;
    my $encoding = Encode::find_encoding($charset);
    if ($encoding) {
        my $copy = $raw;
        my $text = eval { $encoding->decode($copy, Encode::FB_CROAK) };
        return ($text, $charset =~ $NOT_ASCII ? undef : $encoding) if defined $text;
        return ($encoding->decode($raw), undef) if $charset =~ $NOT_ASCII;
    }
    # Unknown or damaged: addresses are ASCII, all other bytes pass unchanged.
    return (Encode::decode('iso-8859-1', $raw), Encode::find_encoding('iso-8859-1'));
}

sub replace_body {
    my ($entity, $bytes, $charset) = @_;
    my $body = MIME::Body::InCore->new($bytes);
    $entity->bodyhandle($body);
    # Other actions prefer this file; it still holds the original.
    delete $entity->{PMX_decoded_path};
    return if !defined $charset;
    $entity->head->mime_attr('Content-Type' => 'text/plain') if !defined $entity->head->get('Content-Type');
    $entity->head->mime_attr('content-type.charset' => $charset) if $charset ne '';
    $entity->head->replace('Content-Transfer-Encoding', 'quoted-printable');
}

# Last resort without any parsing.
sub emergency {
    my ($raw, $is_html) = @_;
    return $is_html
        ? '<p>Dieser Teil der E-Mail konnte nicht sicher aufbereitet werden und wurde entfernt.</p>'
        : "Dieser Teil der E-Mail konnte nicht sicher aufbereitet werden und wurde entfernt.\n"
        if $raw =~ /\0/;
    $raw =~ s/http(s?):/hxxp$1:/gi;
    $raw =~ s/&(?=#|colon|sol|tab|newline)/&amp;/gi if $is_html;
    $raw =~ s/\b(href|src|srcset|action|formaction|background|style|http-equiv)(\s*=)/x-$1$2/gi if $is_html;
    $raw =~ s/\bwww\./www[.]/gi;
    return $raw;
}

# Calls $visit for every text part, also inside forwarded mails.
sub walk {
    my ($entity, $visit, $depth) = @_;
    my $changed = 0;
    if ($entity->head->mime_type =~ m{^(?:multipart/|message/(?:rfc822|global)$)}i
        && $entity->head->mime_encoding =~ /^(?:base64|quoted-printable)$/) {
        # Not allowed by RFC 2046: PMG does not decode it, some mail programs do.
        remove_part($entity);
        return 1;
    }
    if ($entity->parts) {
        for my $part ($entity->parts) { $changed = 1 if walk($part, $visit, $depth) }
        return $changed;
    }
    my $kind = kind_of($entity) or return 0;
    return $visit->($entity, $kind) if $kind ne 'message';

    my $raw = raw_body($entity) // return 0;
    die "E-Mails zu tief verschachtelt\n" if $depth > 5;
    my $parser = MIME::Parser->new;
    $parser->output_to_core(1);
    $parser->tmp_to_core(1);
    $parser->extract_nested_messages(0);
    $parser->extract_uuencode(0);
    $parser->max_depth(50) if $parser->can('max_depth'); # Proxmox build only
    my $inner = $parser->parse_data($raw) or die "Angehaengte E-Mail nicht lesbar\n";
    return 0 if !walk($inner, $visit, $depth + 1);
    my $text = $inner->as_string;
    replace_body($entity, $text);
    $entity->head->replace('Content-Transfer-Encoding', $text =~ /[^\x00-\x7f]/ ? '8bit' : '7bit');
    return 1;
}

sub rewrite_part {
    my ($entity, $kind, $map, $images) = @_;
    my $is_html = $kind eq 'html';
    my $raw = eval { raw_body($entity) };
    $raw //= $@ ? "\0" : return 0; # unreadable: emergency() replaces the part
    my ($bytes, $charset);
    my $done = eval {
        my ($text, $encoding) = decode_text($raw, scalar $entity->head->mime_attr('content-type.charset'));
        my ($new, $changed) = $is_html
            ? PMG::LinkProtect::Rewrite::html($text, $map, $images)
            : PMG::LinkProtect::Rewrite::plain($text, $map);
        return -1 if !$changed;
        $new =~ s/\r\n/\n/g;
        if ($is_html) {
            # Numeric references survive every character set and every <meta charset>.
            $bytes = $encoding
                ? $encoding->encode($new, Encode::FB_HTMLCREF)
                : Encode::encode('ascii', $new, Encode::FB_HTMLCREF);
            $charset = $encoding ? '' : 'UTF-8';
        } else {
            my $copy = $new;
            $bytes = $encoding ? eval { $encoding->encode($copy, Encode::FB_CROAK) } : undef;
            $charset = defined $bytes ? '' : 'UTF-8';
            $bytes //= Encode::encode('UTF-8', $new);
        }
        1;
    };
    return 0 if ($done // 0) == -1;
    ($bytes, $charset) = (emergency($raw, $is_html), '') if !$done;
    replace_body($entity, $bytes, $charset);
    return 1;
}

# Protects one mail. Returns { changed, links, inert, error }. Dies only for a mail
# that cannot be taken apart; protect() below turns that into a removed part.
sub process {
    my ($entity, $lookup, $base, $images) = @_;
    my $own = qr{\A\Q$base\E/link#token=[0-9a-f]{48}\.[0-9a-f]{64}\z};
    my %urls;
    # First pass: only collect the links, so that one request covers the whole mail.
    walk($entity, sub {
        my ($part, $kind) = @_;
        eval {
            my ($text) = decode_text(raw_body($part) // '', scalar $part->head->mime_attr('content-type.charset'));
            my $collect = sub { $urls{ $_[0] } = 1 if $_[0] !~ $own; return undef };
            $kind eq 'html'
                ? PMG::LinkProtect::Rewrite::html($text, $collect)
                : PMG::LinkProtect::Rewrite::plain($text, $collect);
        };
        return 0;
    }, 0);
    my ($portal, $error) = $lookup->(sort keys %urls);
    my $changed = walk($entity, sub {
        my ($part, $kind) = @_;
        return rewrite_part($part, $kind, sub { return $_[0] =~ $own ? $_[0] : $portal->{ $_[0] } }, $images);
    }, 0);
    my $links = grep { defined $portal->{$_} } keys %urls;
    return { changed => $changed, links => $links, inert => keys(%urls) - $links, error => $error };
}

# With $inert no portal is asked at all. Without a valid configuration remote pictures go, too.
sub protect {
    my ($entity, $inert, $config) = @_;
    my $cfg = eval { config($config) };
    my $problem = $inert ? undef : $@;
    chomp $problem if defined $problem;
    my $images = $cfg && $cfg->{remote_images};
    $cfg = undef if $inert;
    my $result = eval {
        process(
            $entity,
            $cfg ? sub { register($cfg, @_) } : sub { ({}, $problem) },
            $cfg ? $cfg->{public_url} : 'https://invalid',
            $images,
        );
    };
    if (!$result) {
        # Nested mail that cannot be read: protect all other parts, take this one out.
        my $error = $@ || 'unbekannter Fehler';
        chomp $error;
        remove_unreadable($entity);
        $result = eval { process($entity, sub { ({}, undef) }, 'https://invalid', $images) }
            // die "Aufbereitung fehlgeschlagen: $error\n";
        @$result{qw(changed error)} = (1, $error);
    }
    # Copied along when PMG splits a mail by recipient; keeps later rules away.
    $entity->{PMX_linkprotect} = 1;
    return $result;
}

sub remove_unreadable {
    my ($entity) = @_;
    if ($entity->parts) {
        remove_unreadable($_) for $entity->parts;
    } elsif ((kind_of($entity) // '') eq 'message') {
        remove_part($entity);
    }
}

sub remove_part {
    my ($entity) = @_;
    $entity->parts([]);
    $entity->preamble([]);
    $entity->epilogue([]);
    replace_body($entity, "Dieser Teil der E-Mail konnte nicht sicher aufbereitet werden und wurde entfernt.\n");
    $entity->head->replace('Content-Type', 'text/plain');
    $entity->head->replace('Content-Transfer-Encoding', '7bit');
}

1;
