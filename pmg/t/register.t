use strict;
use warnings;
use Test::More;
use File::Temp qw(tempdir);
use IO::Socket::SSL;
use JSON::PP;
use PMG::LinkProtect;

my $dir = tempdir(CLEANUP => 1);
$PMG::LinkProtect::DOWN = "$dir/down";
system("openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=localhost -addext subjectAltName=DNS:localhost"
    . " -keyout $dir/key.pem -out $dir/cert.pem 2>/dev/null") == 0 or BAIL_OUT('openssl fehlt');
my $server = IO::Socket::SSL->new(LocalAddr => '127.0.0.1', Listen => 20, ReuseAddr => 1,
    SSL_cert_file => "$dir/cert.pem", SSL_key_file => "$dir/key.pem") or BAIL_OUT("Testserver: $!");
my $base = 'https://localhost:' . $server->sockport;
my $key = 'c' x 64;
my $token = ('a' x 48) . '.' . ('b' x 64);

my $pid = fork;
if (!$pid) {
    # Answers by the word in the first path: see the cases below.
    while (1) {
        my $c = $server->accept or next;
        my ($length, $auth) = (0, '');
        while (my $line = <$c>) {
            last if $line =~ /^\r?\n$/;
            $length = $1 if $line =~ /^content-length:\s*(\d+)/i;
            $auth = $1 if $line =~ /^authorization:\s*(.*?)\r?$/i;
        }
        read($c, my $body, $length);
        open(my $log, '>>', "$dir/requests"); print $log "$length\n"; close $log;
        my $urls = JSON::PP::decode_json($body)->{urls};
        my $what = $urls->[0] =~ m{/case-(\w+)} ? $1 : '';
        my ($status, $links) = (201, [map { m{/null} ? undef : "$base/link#token=$token" } @$urls]);
        $status = 401 if $auth ne "Bearer $key";
        $status = 500 if $what eq 'error';
        $status = 302 if $what eq 'redirect';
        $links = [map { 'https://evil.example/' } @$urls] if $what eq 'foreign';
        $links = [] if $what eq 'short';
        my $answer = $what eq 'garbage' ? 'kein json' : JSON::PP::encode_json({ links => $links });
        sleep 9 if $what eq 'slow';
        print $c "HTTP/1.1 $status X\r\nLocation: https://evil.example/\r\nContent-Length: " . length($answer) . "\r\nConnection: close\r\n\r\n$answer";
        close $c;
    }
}

my $cfg = { public_url => $base, gateway_key => $key, ca_file => "$dir/cert.pem" };
sub ask { unlink "$dir/down"; return PMG::LinkProtect::register($cfg, @_) }

my ($links, $error) = ask('https://example.org/a', 'https://example.org/null', "https://example.org/\x{E4} b");
is($error, undef, 'Anfrage ohne Fehler');
is($links->{'https://example.org/a'}, "$base/link#token=$token", 'Portaladresse');
ok(!exists $links->{'https://example.org/null'}, 'nicht unterstuetzte Adresse fehlt und wird entschaerft');
ok(exists $links->{"https://example.org/\x{E4} b"}, 'Umlaute und Leerzeichen werden kodiert');

unlink "$dir/requests";
($links, $error) = ask(map { "https://example.org/$_" } 1 .. 1500);
is(scalar(keys %$links), 1000, 'hoechstens 1000 Links je Mail');
is(scalar(() = do { open my $f, '<', "$dir/requests"; <$f> }), 5, 'in Paketen zu 200');

for my $case (['error', qr/500/], ['redirect', qr/302/], ['garbage', qr/201/], ['short', qr/201/]) {
    ($links, $error) = ask("https://example.org/case-$case->[0]");
    is_deeply($links, {}, "$case->[0]: keine Adresse");
    like($error, $case->[1], "$case->[0]: gemeldet");
}
($links) = ask('https://example.org/case-foreign');
is_deeply($links, {}, 'fremde Adresse in der Antwort wird verworfen');

my $begin = time;
($links, $error) = ask('https://example.org/case-slow');
is_deeply($links, {}, 'langsamer Server: keine Adresse');
cmp_ok(time - $begin, '<', 8, 'langsamer Server haelt die Mail nicht auf');
$begin = time;
(undef, $error) = PMG::LinkProtect::register($cfg, 'https://example.org/a');
like($error, qr/eben nicht erreichbar/, 'nach einem Fehler folgt eine Pause');
utime(time - 61, time - 61, "$dir/down");
($links, $error) = PMG::LinkProtect::register($cfg, 'https://example.org/a');
is(scalar(keys %$links), 1, 'danach wird es wieder versucht');

{
    local $cfg->{ca_file} = undef;
    ($links, $error) = ask('https://example.org/a');
    is_deeply($links, {}, 'unbekanntes Zertifikat wird abgelehnt');
}
{
    local $cfg->{gateway_key} = 'd' x 64;
    ($links, $error) = ask('https://example.org/a');
    like($error, qr/401/, 'falscher Schluessel');
}
kill 'TERM', $pid;
waitpid $pid, 0;
close $server;
($links, $error) = ask('https://example.org/a');
is_deeply($links, {}, 'Server aus: keine Adresse');
like($error, qr/keine Verbindung/, 'Server aus: gemeldet');

# ---- configuration
for my $case (
    ['{}', qr/public_url/], ['kein json', qr/JSON/], ['{"public_url":"http://p.example"}', qr/public_url/],
    ['{"public_url":"https://p.example"}', qr/gateway_key/], ['{"public_url":"https://p.example/pfad","gateway_key":"' . $key . '"}', qr/public_url/],
    ['{"public_url":"https://p.example","gateway_key":"' . $key . '","remote_images":"false"}', qr/remote_images/],
) {
    open(my $fh, '>', "$dir/c.json"); print $fh $case->[0]; close $fh;
    eval { PMG::LinkProtect::config("$dir/c.json") };
    like($@, $case->[1], "Konfiguration abgelehnt: $case->[0]");
    unlike($@, qr/$key/, 'ohne Schluessel in der Meldung');
}
for my $case (['', 1], [',"remote_images":true', 1], [',"remote_images":false', 0]) {
    open(my $fh, '>', "$dir/c.json"); print $fh qq({"public_url":"https://p.example","gateway_key":"$key"$case->[0]}); close $fh;
    is(PMG::LinkProtect::config("$dir/c.json")->{remote_images}, $case->[1], "Bilder: $case->[1] bei '$case->[0]'");
    my $mail = MIME::Entity->build(Type => 'text/html', Data => '<img src="https://bilder.example/a.png"><a href="https://evil.example/">x</a>');
    PMG::LinkProtect::protect($mail, 1, "$dir/c.json");
    my $out = $mail->bodyhandle->as_string;
    is($out =~ m{src="https://bilder\.example/a\.png"} ? 1 : 0, $case->[1], 'wirkt auf die E-Mail');
    unlike($out, qr/evil\.example/, 'Link bleibt entschaerft');
}
done_testing;
