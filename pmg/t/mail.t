use strict;
use warnings;
use utf8;
use Test::More;
use Encode qw(encode decode);
use MIME::Base64;
use MIME::QuotedPrint;
use MIME::Parser;
use File::Temp qw(tempdir);
use PMG::LinkProtect;
binmode Test::More->builder->$_, ':utf8' for qw(output failure_output);

my $BASE = 'https://portal.example.org';
my $TOKEN = ('a' x 48) . '.' . ('b' x 64);
my $PORTAL = "$BASE/link#token=$TOKEN";

# Parsed as the gateway does it: bodies stay encoded on disk.
sub mail {
    my ($text) = @_;
    my $parser = MIME::Parser->new;
    $parser->output_dir(tempdir(CLEANUP => 1));
    $parser->extract_nested_messages(1);
    $parser->extract_uuencode(0);
    $parser->decode_bodies(0);
    return $parser->parse_data($text);
}

# What a mail program shows: all text parts, decoded.
sub shown {
    my ($entity) = @_;
    my $parser = MIME::Parser->new;
    $parser->output_to_core(1);
    $parser->tmp_to_core(1);
    my @out;
    for my $part ($parser->parse_data($entity->as_string)->parts_DFS) {
        next if !$part->bodyhandle || $part->head->mime_type !~ m{^text/};
        my $charset = $part->head->mime_attr('content-type.charset') // 'utf-8';
        push @out, eval { decode($charset, my $copy = $part->bodyhandle->as_string, 1) } // $part->bodyhandle->as_string;
    }
    return join "\n---\n", @out;
}

my @asked;
sub run {
    my ($entity, $answer) = @_;
    @asked = ();
    my $lookup = sub { @asked = @_; return ({ map { $_ => $PORTAL } $answer ? @_ : () }, undef) };
    return PMG::LinkProtect::process($entity, $lookup, $BASE);
}

sub part {
    my ($type, $encoding, $bytes) = @_;
    $bytes = encode_base64($bytes) if $encoding eq 'base64';
    $bytes = encode_qp($bytes) if $encoding eq 'quoted-printable';
    return "Content-Type: $type\nContent-Transfer-Encoding: $encoding\n\n$bytes\n";
}
sub head { return "From: a\@example.org\nTo: b\@example.org\nSubject: Test\nMIME-Version: 1.0\n" . join('', @_) }

my $html = '<p>Grüße: 5 € www.x.example</p><a href="https://evil.example/a">Klick</a>';
for my $case (
    ['utf-8', 'base64'], ['utf-8', 'quoted-printable'], ['utf-8', '8bit'], ['windows-1252', 'quoted-printable'],
    ['iso-8859-15', '8bit'], ['utf-16', 'base64'], ['utf-16le', 'base64'],
) {
    my ($charset, $encoding) = @$case;
    my $entity = mail(head(part("text/html; charset=$charset", $encoding, encode($charset, my $copy = $html))));
    my $result = run($entity, 1);
    my $out = shown($entity);
    HTML::Entities::decode_entities($out);
    like($out, qr/Grüße: 5 €/, "Text bleibt lesbar ($charset, $encoding)");
    like($out, qr/<a href="\Q$PORTAL\E"/, 'Link fuehrt zum Portal');
    unlike($out, qr/https?:\/\/evil/, 'Original nicht mehr anklickbar');
    is_deeply(\@asked, ['https://evil.example/a', 'https://www.x.example'], 'beide Adressen angefragt');
    is($result->{links}, 2, 'Zaehler');
}

# Everything that made the former action leave a part unchanged.
my %hard = (
    'Entity ausserhalb des Zeichensatzes' => ['text/html; charset=iso-8859-1', '<p>&euro; www.x.example</p><a href="https://evil.example/a">x</a>'],
    'Bytes passen nicht zum Zeichensatz' => ['text/html; charset=utf-8', "<p>\xff</p><a href=\"https://evil.example/a\">x</a>"],
    'unbekannter Zeichensatz' => ['text/plain; charset=x-unknown', "\xe9 https://evil.example/a"],
    'ohne Zeichensatz' => ['text/plain', "\xe9 https://evil.example/a"],
    'utf-7' => ['text/plain; charset=utf-7', 'https://evil.example/a'],
    'andere Textart' => ['text/enriched', 'https://evil.example/a'],
    'AMP' => ['text/x-amp-html', '<a href="https://evil.example/a">x</a>'],
    'defektes UTF-16' => ['text/html; charset=utf-16', "<\0a\0 \0h\0r\0e\0f\0=\0https://evil.example/a>x"],
);
for my $name (sort keys %hard) {
    for my $answer (0, 1) {
        my $entity = mail(head(part($hard{$name}->[0], 'base64', $hard{$name}->[1])));
        run($entity, $answer);
        unlike(shown($entity), qr{https?://evil}, "$name (" . ($answer ? 'Portal' : 'entschaerft') . ')');
    }
}

# Multipart, disclaimer of an earlier action, attached mails.
my $inner = head(part('text/plain; charset=utf-8', 'base64', 'innen https://evil.example/innen'));
my $multi = head("Content-Type: multipart/mixed; boundary=B\n\n--B\n",
    part('text/plain; charset=utf-8', 'base64', 'aussen https://evil.example/a'), "--B\n",
    part('application/pdf', 'base64', "%PDF https://evil.example/pdf"), "--B\n",
    "Content-Type: message/rfc822\n\n$inner\n--B\n",
    part('message/rfc822', 'base64', $inner), "--B--\n");
my $entity = mail($multi);
my $pdf = ($entity->parts)[1]->as_string;
run($entity, 0);
my $out = $entity->as_string;
is(($entity->parts)[1]->as_string, $pdf, 'andere Anhaenge bleiben bytegleich');
my @texts = shown($entity) =~ /hxxps:\/\/evil\[\.\]example\/(\w+)/g;
is_deeply([sort @texts], ['a', 'innen'], 'aussen und in der weitergeleiteten Mail entschaerft') or diag shown($entity);
is(scalar(() = $out =~ /wurde entfernt/g), 1, 'unzulaessig kodierte Mail wird entfernt');
$entity = mail(head("Content-Type: multipart/mixed; boundary=B\nContent-Transfer-Encoding: base64\n\n",
    encode_base64("--B\n" . part('text/plain', '7bit', 'https://evil.example/a') . "--B--\n")));
run($entity, 0);
like(shown($entity), qr/entfernt/, 'unzulaessig kodierte Mehrteile werden entfernt');

$entity = mail(head(part('text/plain', 'base64', 'alt')));
$entity->{PMX_decoded_path} = '/dev/null';
$entity->bodyhandle(MIME::Body::InCore->new("neu https://evil.example/a\nHaftungsausschluss\n"));
run($entity, 0);
like(shown($entity), qr{neu hxxps://evil\[\.\]example/a\s+Haftungsausschluss}, 'Aenderungen frueherer Aktionen bleiben erhalten');
ok(!exists $entity->{PMX_decoded_path}, 'spaetere Aktionen lesen nicht das Original');

# Mails without links are not touched at all.
my $clean = head(part('text/plain; charset=utf-8', '8bit', encode('UTF-8', "Hallo Jörg,\n\nTermin am 01.12.2026.\n")));
$entity = mail($clean);
my $before = $entity->as_string;
is(run($entity, 1)->{changed}, 0, 'ohne Links keine Aenderung');
is($entity->as_string, $before, 'und bytegleich');

# Links of the own portal survive, e.g. in replies; look-alikes do not.
$entity = mail(head(part('text/plain', '8bit', "$PORTAL $BASE/link#token=falsch $BASE.evil.example/link#token=$TOKEN")));
run($entity, 0);
is(shown($entity) =~ s/\s+\z//r, "$PORTAL hxxps://portal[.]example[.]org/link#token=falsch hxxps://portal[.]example[.]org[.]evil[.]example/link#token=$TOKEN",
    'nur echte Portaladressen bleiben');

$entity = mail(head(part('message/global', '7bit', head(part('text/plain', 'base64', 'https://evil.example/a')))));
run($entity, 0);
like($entity->as_string, qr/hxxps/, 'message/global wird ebenfalls bearbeitet');

# Unreadable parts are taken out, the rest is still delivered.
my $deep = head(part('text/plain', '7bit', 'https://evil.example/a'));
$deep = head(part('message/global', '7bit', $deep)) for 1 .. 8;
$entity = mail($deep);
my $result = PMG::LinkProtect::protect($entity, 1);
ok($result->{error} && $result->{changed}, 'zu tiefe Verschachtelung wird gemeldet');
like($entity->as_string, qr/entfernt/, 'und der Teil entfernt');
$entity = mail(head(part('text/plain', '7bit', 'https://evil.example/a')));
$result = PMG::LinkProtect::protect($entity, 0, '/nicht/vorhanden.json');
like($result->{error}, qr/nicht lesbar/, 'fehlende Konfiguration wird gemeldet');
like(shown($entity), qr{hxxps://evil\[\.\]}, 'und die Mail entschaerft');

done_testing;
