package PMG::LinkProtect::Rewrite;

# Rewrites links in decoded mail text. No network, no PMG dependency.
#
# Every function takes a mapper: it receives an absolute http(s) URL and returns
# the portal address, or undef if the link has to become inert. Whatever is not
# known to be harmless is removed. Nothing here ever returns a clickable original.

use strict;
use warnings;
use HTML::Parser 3.56;
use HTML::Entities qw(encode_entities);

# File names such as "Rechnung.pdf" are no host names.
my $FILES = join '|', qw(
    avi bat bmp css csv dll doc docm docx eml exe gif htm html ics img iso jpeg jpg js json log
    mp3 mp4 msg msi odp ods odt pdf php png ppt pptx rar rtf svg tif tiff txt vcf wav webp
    xls xlsm xlsx xml
);
# Names that are only valid inside a network.
my $LOCAL = join '|', qw(arpa corp home internal intranet invalid lan local localdomain localhost localnet private);
my $LABEL = qr{[\p{L}\p{N}](?:[\p{L}\p{N}-]*[\p{L}\p{N}])?};
my $TLD = qr{(?:[a-z]{2,24}|[A-Z]{2,24}|(?i:xn--)[A-Za-z0-9-]{2,59})};

# One pass over visible text: URL, mail address, IP address, bare host name.
my $TOKEN = qr{
    (?<url> https?:[/\\]{2}[^\s<>"\x00-\x1f]+ | (?<![\w@])www\.[^\s<>"\x00-\x1f]+ )
  | (?<mail> (?<![\w.+-])[\w.+-]+\@(?:$LABEL\.)+[\p{L}\p{N}-]+ )
  | (?<ip> (?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?![\w]|\.\d) )
  | (?<host> (?<![\w@./-])(?:$LABEL\.)+$TLD(?![\w@-]|\.[\p{L}\p{N}]) )
  | (?<scheme> https?:(?=[/\\]) | (?<![\w.+-])[a-z][a-z0-9+.-]{1,20}:[/\\]{2}[^\s<>"/\\]* )
}xi;

sub dots {
    my ($text) = @_;
    $text =~ s/\./[.]/g;
    return $text;
}

# "https://example.org/a.b" -> "hxxps://example[.]org/a.b"
sub defang {
    my ($url) = @_;
    $url =~ s{^http}{hxxp}i;
    $url =~ s{^((?:hxxps?:[/\\]*)?)([^/\\?#]*)}{$1 . dots($2)}ei;
    # A second address inside the first one, e.g. a redirect parameter.
    $url =~ s{http(s?:[/\\])}{hxxp$1}gi;
    $url =~ s{\bwww\.}{www[.]}gi;
    return $url;
}

sub host_of {
    my ($url) = @_;
    return $url =~ m{^https?://(?:[^/?#]*\@)?([^/?#:]+)}i ? dots(lc $1) : 'unbekannt';
}

# Splits off punctuation that belongs to the sentence, not to the URL.
sub split_tail {
    my ($url) = @_;
    my ($body, $tail) = $url =~ /^(.*?)([.,;:!?'*_\]}\x{201C}\x{201D}\x{00BB}\x{2026})]*)\z/s;
    # Closing brackets stay with the URL as long as it has an open one for them.
    my $open = ($body =~ tr/(//) - ($body =~ tr/)//);
    my $keep = 0;
    while ($tail =~ /\)/g) {
        last if --$open < 0;
        $keep = pos $tail;
    }
    return ($body . substr($tail, 0, $keep), substr($tail, $keep));
}

# Reads an address the way browsers do. Returns (kind, value):
# web = absolute http(s) URL, keep = harmless, drop = everything else.
sub classify {
    my ($value) = @_;
    $value //= '';
    $value =~ s/[\t\r\n\0]//g;
    $value =~ s/^[\x00-\x20\x{A0}]+|[\x00-\x20\x{A0}]+$//g;
    return ('keep', $value) if $value eq '' || $value =~ /^#/;
    return ('keep', $value) if $value =~ /^(?:mailto|tel|cid|mid):/i;
    if ($value =~ s{^(https?):[/\\]*}{}i) {
        my $scheme = lc $1;
        return ('web', "$scheme://" . slashes($value));
    }
    return ('web', 'https://' . slashes($value)) if $value =~ s{^[/\\]{2,}}{};
    return ('web', 'https://' . slashes($value)) if $value =~ /^www\./i;
    return ('drop', $value);
}

sub slashes {
    my ($rest) = @_;
    my ($path, $query) = $rest =~ /^([^?#]*)(.*)$/s;
    $path =~ tr{\\}{/};
    return $path . $query;
}

# Makes text inert. With $link it returns replacements for complete URLs.
sub text {
    my ($text, $escape, $link) = @_;
    my ($out, $changed, $pos) = ('', 0, 0);
    while ($text =~ /$TOKEN/g) {
        my ($start, $end) = ($-[0], $+[0]);
        my %t = %+;
        my $new;
        my $safe = 0;
        if (defined $t{url}) {
            my ($url, $tail) = split_tail($t{url});
            $new = $link ? $link->($url) : undef;
            $safe = defined $new;
            $new //= defang($url);
            $end -= length($tail);
        } elsif (defined $t{ip}) {
            next if grep { $_ > 255 } split /\./, $t{ip};
            $new = dots($t{ip});
        } elsif (defined $t{host}) {
            next if $t{host} =~ /\.(?:$FILES)\z/i;
            $new = dots($t{host});
        } elsif (defined $t{scheme}) {
            next if $t{scheme} =~ /^hxxps?:/i;
            $new = $t{scheme};
            if ($new =~ /^http/i) { $new = defang($new) }
            else { $new =~ s{^([^:]+):(.*)$}{"$1\[:]" . dots($2)}es }
        } else {
            next;
        }
        $changed = 1;
        $out .= $escape->(substr($text, $pos, $start - $pos)) . ($safe ? $new : $escape->($new));
        $pos = $end;
        pos($text) = $end;
    }
    $out .= $escape->(substr($text, $pos));
    return ($out, $changed);
}

# text/plain: every URL becomes "<portal address> (example[.]org)".
sub plain {
    my ($text, $map) = @_;
    my ($out, $changed) = text($text, sub { $_[0] }, sub {
        my ($kind, $url) = classify($_[0]);
        my $portal = $kind eq 'web' ? $map->($url) : undef;
        return undef if !defined $portal;
        return $portal if $portal eq $url; # already protected, e.g. in a reply
        return $portal . ' (' . host_of($url) . ')';
    });
    # "<https://...>" keeps its brackets around the address only.
    $out =~ s{(<https://[^\s<>]+) (\([^\s()]+\))>}{$1> $2}g if $changed;
    return ($out, $changed);
}

# The normalized address of a picture on a public web server, otherwise undef.
# Local names, IP addresses, ports and credentials would reach into the own network.
sub image_url {
    my ($value) = @_;
    my ($kind, $url) = classify($value);
    return undef if $kind ne 'web' || length($url) > 8192;
    my ($scheme, $host, $rest) = $url =~ m{\A(https?)://([^/?#]+)(.*)\z}s or return undef;
    return undef if $host !~ /\A(?:$LABEL\.)+$TLD\z/ || $host =~ /\.(?:$LOCAL)\z/i;
    $rest =~ s{([\x00-\x20<>"`\\])}{sprintf '%%%02X', ord $1}ge;
    return "$scheme://$host$rest";
}

my $CSS_URL = qr{url\s*\(\s*(?<value>"[^"]*"|'[^']*'|[^)]*)\s*\)?}i;

sub css {
    my ($css, $images) = @_;
    # Inside <svg> browsers read the content of <style> as markup.
    my $changed = $css =~ s/<(?!!--)//g ? 1 : 0;
    my $plain = $css;
    $changed = 1 if $css =~ s/\bwww\./www[.]/gi;
    $plain =~ s{/\*.*?\*/}{}gs;
    $plain =~ s{\\([0-9a-f]{1,6})\s?}{my $n = hex $1; $n && $n < 0x110000 ? chr($n) : ''}gei;
    $plain =~ tr/\\//d;
    return ($css, $changed)
        if $plain !~ m{url\s*\((?!\s*["']?\s*(?:cid:|data:image/))|\@import|//|expression\s*\(|behaviou?r\s*:|-moz-binding}i;
    # Something external: continue with the readable form and take the addresses out.
    # Pictures that may stay are set aside, so that the last steps do not touch them.
    my ($property, @saved) = ('');
    $plain =~ tr/\x{E000}\x{E001}//d;
    $plain =~ s{\@import[^;]*;?}{}gi;
    $plain =~ s{$CSS_URL|(?<end>[;\{\}])|(?<![\w-])(?<name>[a-z-]+)\s*:}{
        my ($all, $value, $end, $name) = ($&, $+{value}, $+{end}, $+{name});
        if (defined $end) { $property = '' }
        elsif (defined $name) { $property = lc $name }
        else {
            $value =~ s/^["']|["']$//g;
            my $keep;
            if ($value =~ m{\A\s*(?:cid:|data:image/)[\w+/=:;,.\@%\s-]*\z}i) {
                $keep = $value;
            } elsif ($images && $property =~ /\Abackground(?:-image)?\z/) {
                $keep = image_url($value);
                # Entities would be decoded inside <svg><style>.
                $keep = undef if defined $keep && $keep =~ /&(?:#|\w+;)/;
                $keep =~ s{(['()])}{sprintf '%%%02X', ord $1}ge if defined $keep;
            }
            $all = 'none';
            if (defined $keep) { push @saved, qq{url("$keep")}; $all = "\x{E000}$#saved\x{E001}" }
        }
        $all;
    }gei;
    $plain =~ s{(?:https?:)?//}{}gi;
    $plain =~ s/\bwww\./www[.]/gi;
    $plain =~ s{expression\s*\(|behaviou?r\s*:|-moz-binding\s*:}{x-removed:}gi;
    $plain =~ tr/<>//d;
    $plain =~ s/\x{E000}(\d+)\x{E001}/$saved[$1]/g;
    return ($plain, 1);
}

my %DROP_TAG = map { $_ => 1 } qw(base link object embed applet param portal);
# Attributes that load or call something. "src" may still point into the mail itself.
my %LOADS = map { $_ => 1 } qw(
    src background poster lowsrc dynsrc srcset imagesrcset data action formaction ping cite
    longdesc codebase classid archive manifest profile icon base src-disabled
);
# Where a remote picture is only a picture; v:* is Outlook.
my %IMAGE = (
    src => qr{\A(?:img|v:(?:fill|image|imagedata))\z},
    background => qr{\A(?:body|table|thead|tbody|tfoot|tr|td|th)\z},
);

# With $images pictures on public web servers stay; everything else that loads is removed.
sub html {
    my ($html, $map, $images, $depth) = @_;
    $depth //= 0;
    die "HTML zu tief verschachtelt\n" if $depth > 5;
    my ($out, $changed, $anchor, $raw_element) = ('', 0, 0, ''); # inside <a>, inside style/title/textarea

    my $attr = sub { return encode_entities($_[0], q{<>&"'}) };
    my $escape = sub { return encode_entities($_[0], q{<>&"}) };

    my $start = sub {
        my ($tag, @pairs) = @_;
        $tag = lc $tag;
        if ($tag !~ /^[a-z][a-z0-9:._-]*$/ || $DROP_TAG{$tag}) { $changed = 1; return; }
        my $closed = $tag =~ s{/$}{};
        my (%seen, @keep, $target);
        while (my ($name, $value) = splice(@pairs, 0, 2)) {
            $name = lc $name;
            if ($name eq '/') { $closed = 1; next; }
            next if $seen{$name}++; # browsers use the first one
            my ($local) = $name =~ /([^:]*)$/;
            $value //= '';
            if ($name !~ /^[a-z_][a-z0-9:._-]*$/ || $local =~ /^on/) { $changed = 1; next; }
            if ($name =~ /^xmlns(?::|$)/) { push @keep, [$name, $value]; next; }
            if ($local eq 'href') {
                my ($kind, $url) = classify($value);
                if ($kind eq 'keep') { push @keep, [$name, $value]; next; }
                my $portal = $kind eq 'web' ? $map->($url) : undef;
                if (defined $portal && $portal eq $url) { push @keep, [$name, $portal]; next; }
                $changed = 1;
                $target = $kind eq 'web' ? host_of($url) : 'unbekannt';
                push @keep, [$name, $portal] if defined $portal;
                $target = (defined $portal ? "Gesch\x{FC}tzter Link: " : 'Entfernter Link: ') . $target;
                next;
            }
            if ($LOADS{$local}) {
                if ($value =~ m{^\s*(?:cid:|data:image/(?!svg)|#)}i) { push @keep, [$name, $value]; next; }
                my $image = $images && $IMAGE{$name} && $tag =~ $IMAGE{$name} ? image_url($value) : undef;
                push @keep, [$name, $image] if defined $image;
                $changed = 1 if !defined $image || $image ne $value;
                next;
            }
            if ($local eq 'style') {
                my ($new, $touched) = css($value, $images);
                $changed = 1 if $touched;
                push @keep, [$name, $new];
                next;
            }
            if ($value =~ m{^[\x00-\x20]*(?:[a-z][a-z0-9+.-]*:)?[/\\]{2}|^\s*(?:java|vb)script:}i) {
                $changed = 1;
                next;
            }
            if ($local =~ /^(?:alt|title|summary|aria-label|placeholder)$/ || $value =~ m{https?:|[/\\]{2}|www\.}i) {
                my ($new, $touched) = text($value, sub { $_[0] });
                $changed = 1 if $touched;
                push @keep, [$name, $new];
                next;
            }
            push @keep, [$name, $value];
        }
        if ($tag eq 'meta' && grep { $_->[0] eq 'http-equiv' && $_->[1] !~ /^\s*(?:content-type|x-ua-compatible)\s*$/i } @keep) {
            $changed = 1;
            return;
        }
        if (defined $target) {
            @keep = grep { $_->[0] ne 'title' } @keep;
            push @keep, ['title', $target];
        }
        $anchor++ if $tag eq 'a' && !$closed;
        $raw_element = $tag if $tag =~ /^(?:style|title|textarea)$/ && !$closed;
        $out .= "<$tag" . join('', map { qq{ $_->[0]="} . $attr->($_->[1]) . '"' } @keep) . ($closed ? ' />' : '>');
    };

    my $end = sub {
        my ($tag) = @_;
        $tag = lc $tag;
        if ($tag !~ /^[a-z][a-z0-9:._-]*$/ || $DROP_TAG{$tag}) { $changed = 1; return; }
        $anchor-- if $tag eq 'a' && $anchor > 0;
        $raw_element = '' if $tag eq $raw_element;
        $out .= "</$tag>";
    };

    my $visible = sub {
        my ($raw, $decoded) = @_;
        if ($raw_element eq 'style') {
            my ($new, $touched) = css($raw, $images);
            $changed = 1 if $touched;
            $out .= $new;
            return;
        }
        my ($new, $touched) = text($decoded, $escape, $anchor || $raw_element ? undef : sub {
            my ($kind, $url) = classify($_[0]);
            my $portal = $kind eq 'web' ? $map->($url) : undef;
            return undef if !defined $portal;
            # Mail programs would link this text anyway; link it to the portal instead.
            return '<a href="' . $attr->($portal) . '">' . $escape->($portal eq $url ? $url : defang($_[0])) . '</a>';
        });
        if ($touched) {
            $changed = 1;
            $out .= $new;
        } else {
            # A stray "<" could open a tag in another parser.
            $changed = 1 if $raw =~ s/</&lt;/g;
            $out .= $raw;
        }
    };

    my $comment = sub {
        my ($raw) = @_;
        # Outlook evaluates conditional comments, so their content is mail content.
        if ($raw =~ /^<!--\[if [^\]<>]*\]>(?:<!)?(?:\s*--\s*)?-->$/i || $raw =~ /^<!--\s*<!\[endif\]-->$/i) {
            $out .= $raw;
        } elsif ($raw =~ /^<!--(\[if [^\]<>]*\]>)(.*)<!\[endif\]\s*-->$/is) {
            my ($condition, $inner) = ($1, $2);
            my ($new, $touched) = html($inner, $map, $images, $depth + 1);
            $changed = 1 if $touched;
            $out .= $touched ? "<!--$condition$new<![endif]-->" : $raw;
        } else {
            $changed = 1 if $raw =~ m{[/\\]{2}|href|src|<|www\.}i;
        }
    };

    my $parser = HTML::Parser->new(api_version => 3);
    $parser->unbroken_text(1);
    $parser->ignore_elements(qw(script iframe frame xmp noembed noframes plaintext));
    $parser->handler(start => $start, 'tagname,@attr');
    $parser->handler(end => $end, 'tagname');
    $parser->handler(text => $visible, 'text,dtext');
    $parser->handler(comment => $comment, 'text');
    $parser->handler(declaration => sub {
        my ($raw) = @_;
        if ($raw =~ /^<!DOCTYPE[^<>]*>$/i || $raw =~ /^<!\[(?:if [^\]<>]*|endif)\]>$/i) { $out .= $raw }
        else { $changed = 1 }
    }, 'text');
    $parser->handler(process => sub { $changed = 1 if $_[0] !~ /^<\?xml\b[^<>]*>$/i }, 'text');
    $changed = 1 if $html =~ /<\s*(?:script|iframe|frame|xmp|noembed|noframes|plaintext)\b/i;
    $parser->parse($html);
    $parser->eof;
    return ($out, $changed);
}

1;
