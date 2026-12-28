use strict;
use warnings;
use Test::More;
use File::Path qw(make_path);
use File::Temp qw(tempdir);

# Runs the installer against a directory instead of a gateway.
my $root = tempdir(CLEANUP => 1);
make_path("$root/usr/share/perl5/PMG/RuleDB", "$root/etc/pmg");
system("cp -R t/stub/PVE t/stub/PMG $root/usr/share/perl5/ && rm -r $root/usr/share/perl5/PMG/LinkProtect") == 0 or die;
my $defang = "$root/usr/share/perl5/PMG/RuleDB/Defang.pm";
my $own = "$root/usr/share/perl5/PMG/LinkProtect";
sub slurp { open(my $fh, '<', $_[0]) or return undef; local $/; return <$fh> }
sub spurt { open(my $fh, '>', $_[0]) or die; print $fh $_[1]; close $fh }
my $first = slurp('t/stub/PMG/LinkProtect/DefangOriginal.pm');
my $key = 'c' x 64;
sub install {
    my ($input, @args) = @_;
    spurt("$root/input", $input);
    my $out = `LINKPROTECT_ROOT=$root sh ./install.sh @args <$root/input 2>&1`;
    return ($? >> 8, $out);
}

my ($code, $out) = install('');
isnt($code, 0, 'ohne vorhandene Defang.pm keine Installation');

spurt($defang, $first);
($code, $out) = install("http://portal.example.org\n$key\n");
isnt($code, 0, 'ungueltige Portaladresse abgelehnt');
is(slurp($defang), $first, 'Defang.pm unveraendert');
ok(!-e "$root/etc/pmg/linkprotect.json", 'keine Konfiguration geschrieben');

spurt($defang, "package PMG::RuleDB::Defang;\nsub broken {\n");
my $broken = slurp($defang);
($code, $out) = install("https://portal.example.org\n$key\n");
isnt($code, 0, 'Selbsttest erkennt eine unbrauchbare Vorlage');
is(slurp($defang), $broken, 'und veraendert nichts');

spurt($defang, $first);
($code, $out) = install("https://portal.example.org\n$key\n");
is($code, 0, 'Installation') or diag $out;
unlike($out, qr/$key/, 'Schluessel erscheint nicht in der Ausgabe');
is(slurp("$own/DefangOriginal.pm"), $first, 'Original uebernommen');
like(slurp($defang), qr/linkprotect/, 'Erweiterung aktiv');
is((stat "$root/etc/pmg/linkprotect.json")[2] & 0777, 0640, 'Konfiguration nicht fuer alle lesbar');
is(scalar(() = glob "$root/var/backups/linkprotect/Defang.pm.*"), 1, 'Sicherung angelegt');

($code, $out) = install('');
is($code, 0, 'Aktualisierung ohne Rueckfrage') or diag $out;
is(slurp("$own/DefangOriginal.pm"), $first, 'Original bleibt das Original');

my $changed = "$first# neue Fassung\n";
spurt($defang, $changed);
($code, $out) = install('');
is(slurp("$own/DefangOriginal.pm"), $changed, 'inzwischen ersetzte Defang.pm wird neu uebernommen');

($code, $out) = install('', '--entfernen');
is($code, 0, 'Entfernen') or diag $out;
is(slurp($defang), $changed, 'urspruengliche Datei wieder aktiv');
ok(!-e $own && !-e "$root/usr/share/perl5/PMG/LinkProtect.pm", 'keine Reste');
($code) = install('', '--entfernen');
isnt($code, 0, 'zweites Entfernen meldet einen Fehler');

# Check tool
spurt("$root/mail.eml", "Subject: x\nContent-Type: text/plain\n\nhttps://evil.example/a\n");
$out = `perl ./linkprotect-check --mail $root/mail.eml 2>&1`;
like($out, qr/0 Links zum Portal, 1 entschaerft/, 'Pruefwerkzeug meldet das Ergebnis');
like($out, qr{hxxps://evil\[\.\]example/a}, 'und gibt die E-Mail aus');
done_testing;
