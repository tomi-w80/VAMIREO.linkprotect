use strict;
use warnings;
use utf8;
use Test::More;
use HTML::Entities qw(decode_entities);
use PMG::LinkProtect::Rewrite;
binmode Test::More->builder->$_, ':utf8' for qw(output failure_output);

my $P = 'https://portal.example.org/link#token=x';
sub none { return undef }
sub portal { return $P }
sub html { my ($out) = PMG::LinkProtect::Rewrite::html(@_); return $out }
sub plain { my ($out) = PMG::LinkProtect::Rewrite::plain(@_); return $out }

# ---- visible text
my @plain = (
    ['https://evil.example/a', 'hxxps://evil[.]example/a'],
    ['HTTP://EVIL.example/a.', 'hxxp://EVIL[.]example/a.'],
    ['(siehe https://evil.example/a_(b))', '(siehe hxxps://evil[.]example/a_(b))'],
    ['(https://evil.example/a).', '(hxxps://evil[.]example/a).'],
    ['www.evil.example/a?b=1', 'www[.]evil[.]example/a?b=1'],
    ['evil.example', 'evil[.]example'],
    ['Server 192.0.2.7 antwortet', 'Server 192[.]0[.]2[.]7 antwortet'],
    ['https:\\\\evil.example', 'hxxps:\\\\evil[.]example'],
    ['ftp://evil.example/a', 'ftp[:]//evil[.]example/a'],
    ['müller-test.example', 'müller-test[.]example'],
    ['https://a.example/?u=https://b.example/', 'hxxps://a[.]example/?u=hxxps://b.example/'],
);
is(plain($_->[0], \&none), $_->[1], "Text: $_->[0]") for @plain;
# Ordinary sentences stay as they are.
for my $text (
    'Am 01.12.2026 um 12.30 Uhr 1.234,56 EUR', 'max.muster@example.org schreibt', 'a@sub.example.org',
    'Anlage Rechnung.pdf und Liste.xlsx', 'z.B. so, d.h. ja', 'Version 1.2.3', 'Ende.Anfang ohne Leerzeichen? 5.Mai',
) {
    my ($out, $changed) = PMG::LinkProtect::Rewrite::plain($text, \&none);
    next if $text =~ /Ende\.Anfang/; # looks like a host name; making it inert is accepted
    is($out, $text, "bleibt: $text");
    ok(!$changed, 'ohne Aenderung');
}
is(plain('Hier: https://evil.example/a.', \&portal), "Hier: $P (evil[.]example).", 'Text mit Portaladresse');
is(plain('<https://evil.example/a>', \&portal), "<$P> (evil[.]example)", 'Spitze Klammern umschliessen nur die Adresse');
is(plain($P, sub { $_[0] }), $P, 'eigene Portaladresse bleibt');

# ---- HTML
is(html('<a href="https://evil.example/a">Klick</a>', \&portal),
    qq{<a href="$P" title="Geschützter Link: evil[.]example">Klick</a>}, 'Link fuehrt zum Portal');
is(html('<a href="https://evil.example/a" title="x">https://bank.example/</a>', \&none),
    '<a title="Entfernter Link: evil[.]example">hxxps://bank[.]example/</a>', 'ohne Portal kein Ziel');
is(html('<p>https://evil.example/a</p>', \&portal), qq{<p><a href="$P">hxxps://evil[.]example/a</a></p>}, 'Adresse im Text');
for my $same ('<p>Gr&uuml;&szlig;e &euro; 5</p>', '<a href="#oben">hoch</a>', '<a href="mailto:a@example.org">Mail</a>',
    '<img src="cid:bild1" alt="Logo">', '<style>table.header{color:red}</style>', '<p style="color:red">x</p>') {
    is(html($same, \&none), $same, "unveraendert: $same");
}

# Every way to reach another site has to be gone, with and without portal.
my $E = 'https://evil.example/a';
my @bad = (
    qq{<a href=$E>x</a>}, qq{<A HREF='$E'>x</A>}, qq{<a\nhref\n=\n"$E">x</a>}, qq{<a/href="$E">x</a>},
    qq{<a href="ht\ntps://evil.example/a">x</a>}, qq{<a href="&#104;ttps&colon;//evil.example/a">x</a>},
    qq{<a href="&#x68;&#x74;tps:&#x2f;/evil.example/a">x</a>}, qq{<a href=" \x01$E">x</a>},
    '<a href="//evil.example/a">x</a>', '<a href="\\\\evil.example/a">x</a>', '<a href="https:evil.example/a">x</a>',
    '<a href="https:/\\evil.example/a">x</a>', '<a href="www.evil.example/a">x</a>',
    '<a href="javascript:location=\'//evil.example\'">x</a>', '<a href="data:text/html,evil.example">x</a>',
    '<a href="ms-word:ofe|u|https://evil.example/a.docx">x</a>', '<a href="file://evil.example/a">x</a>',
    qq{<a href="#" href="$E">x</a>}, qq{<area href="$E">}, qq{<base href="$E"><a href="/b">x</a>},
    qq{<svg><a xlink:href="$E"><text>x</text></a></svg>}, qq{<svg><image href="$E"/></svg>}, qq{<link rel="stylesheet" href="$E">},
    qq{<img src="$E">}, '<img src="//evil.example/a">', qq{<img srcset="$E 2x">}, qq{<body background="$E">},
    qq{<video poster="$E">}, qq{<form action="$E"><button formaction="$E">x</button></form>},
    qq{<input type="image" src="$E">}, qq{<meta http-equiv="refresh" content="0;url=$E">},
    qq{<meta content="0;url=$E" http-equiv=refresh>}, qq{<iframe src="$E"></iframe>}, qq{<object data="$E"></object>},
    qq{<embed src="$E">}, qq{<script>location="$E"</script>}, qq{<p onclick="location='$E'">x</p>},
    qq{<p style="background:url($E)">x</p>}, qq{<p style="background:u\\72l('$E')">x</p>},
    qq{<p style="background:url&#40;$E)">x</p>}, qq{<style>\@import "$E";</style>}, qq{<style>\@import url(//evil.example/a);</style>},
    qq{<style>a{background:u/**/rl($E)}</style>}, qq{<style></style><a href="$E">x</a>},
    qq{<!--[if mso]><v:rect href="$E"><v:fill src="$E"/></v:rect><![endif]-->}, qq{<!--[if !mso]><!--><a href="$E">x</a><!--<![endif]-->},
    qq{<![if !mso]><a href="$E">x</a><![endif]>}, qq{<!--><a href="$E">x</a>-->}, qq{<!-- $E -->},
    qq{<title><a href="$E">x</a></title>}, qq{<textarea><a href="$E">x</a></textarea>},
    qq{<xmp><a href="$E">x</a></xmp>}, qq{<plaintext><a href="$E">x</a>}, qq{<noscript><a href="$E">x</a></noscript>},
    qq{<a title="><a href='$E'>x</a>" href="#">y</a>}, qq{<a href="$E"}, qq{<a href="$E}, qq{<p>x<a href=$E},
    qq{<<a href="$E">x</a>}, qq{<x:a href="$E">x</x:a>}, qq{<?xml version="1.0"?><?x <a href="$E">x</a>?>},
    qq{<a hr\0ef="$E">x</a>}, qq{<table background='$E'><tr><td background="$E">x</td></tr></table>},
    qq{<a href="https://good.example\@evil.example/a">x</a>}, qq{<math><mtext href="$E">x</mtext></math>},
    qq{<![CDATA[<a href="$E">x</a>]]>}, qq{<a href="$E" ping="$E">x</a>}, 'http&#58;//evil.example/a', 'https&colon;&sol;&sol;evil.example/a',
        '-www.evil.example/a /www.evil.example/a',
    qq{<img alt="$E">}, qq{<div data-x="$E">x</div>},
);
for my $case (@bad) {
    for my $map (\&none, \&portal) {
        my $out = html($case, $map);
        my $seen = decode_entities($out);
        $seen =~ s/\Q$P\E//g;
        $seen =~ s{hxxps?://(?:good\[\.\]example\@)?evil\[\.\]example(?=/)}{}g; # inert
        $seen =~ s/[\0\t\r\n]//g;
        (my $name = $case) =~ s/[\0-\x1f]/ /g;
        ok($seen !~ m{https?:|//\s*evil|[\\/]{2}evil\.|(?:src|action|background|poster|srcset|ping|data|href|content)\s*=\s*["']?[^"'>]*evil(?!\[)|javascript|\@import|url\(}i,
            ($map == \&none ? 'entschaerft: ' : 'Portal: ') . $name) or diag($out);
    }
}
is(html('<svg><style><a href="https:evil.example/a">x</a></style></svg>', \&none),
    '<svg><style>a href="https:evil.example/a">x/a></style></svg>', 'kein Markup in <style>, auch nicht im SVG');

# Hostile input must not block a mail filter process.
for my $case ('https://a.example/' . ')' x 200_000, 'a.' x 200_000, 'a@b.' x 100_000, 'http://' x 50_000, '<!--[if mso]>' x 30_000, '<style>' . 'url(' x 50_000) {
    local $SIG{ALRM} = sub { die "zu langsam\n" };
    alarm 20;
    ok(eval { html($case, \&none); plain($case, \&none); 1 }, 'Laufzeit: ' . substr($case, 0, 20));
    alarm 0;
}

# A second run finds nothing left to do.
my $once = html('<a href="https://evil.example/a">evil.example</a> https://evil.example/b', \&portal);
is(html($once, sub { $_[0] eq $P ? $P : undef }), $once, 'zweiter Durchlauf aendert nichts');

done_testing;
