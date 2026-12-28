use strict;
use warnings;
use Test::More;
use MIME::Entity;
use PMG::ModGroup;
use PMG::RuleDB;

my $class = 'PMG::RuleDB::Defang';
sub mail { return MIME::Entity->build(From => 'a@example.org', To => 'b@example.org', Subject => 'Gr=C3=BC=C3=9Fe', Type => 'text/plain', Data => 'https://evil.example/a') }
sub run {
    my ($action, $group, @targets) = @_;
    return $action->execute({ logid => 'ID' }, undef, $group, \@targets, {}, { RULE => 'Regel' }, undef);
}
sub calls { my @calls = splice @PMG::RuleDB::Defang::CALLS; return scalar @calls ? \@calls : undef }

# Rules with the modes of the original action run its code with the same arguments.
my $mail = mail();
run($class->new, PMG::ModGroup->new([['a', 'b'], $mail]), 'a', 'b');
my $calls = calls();
is(scalar(@$calls), 1, 'bisherige Modi laufen im Original');
is_deeply($calls->[0]->[3], ['a', 'b'], 'mit denselben Empfaengern');
is($mail->bodyhandle->as_string, 'https://evil.example/a', 'und nur dort');
is($class->new->short_desc, 'original', 'Kurztext des Originals');

# New modes: every recipient group, not only the first.
my @mails = (mail(), mail());
my $group = PMG::ModGroup->new([['a'], $mails[0]], [['b'], $mails[1]]);
run($class->new(defang_mode => 'inert', mark_subject => 1), $group, 'a', 'b');
is(calls(), undef, 'neuer Modus ohne Original');
like($_->bodyhandle->as_string, qr{^hxxps://evil\[\.\]example/a}, 'jede Empfaengergruppe entschaerft') for @mails;
like(PMG::Utils::decode_rfc1522($mails[1]->head->get('Subject')), qr/^\[GEPRUEFT\] /, 'Betreff markiert');
like($PVE::SafeSyslog::LOG[-1], qr/^info ID: linkprotect: 0 links protected, 1 made inert \(rule: Regel\)$/, 'Protokoll');
ok(!(grep { /evil/ } @PVE::SafeSyslog::LOG), 'ohne Ziele im Protokoll');

# Later rules must not break protected links, but still handle other recipients.
push @{ $group->{groups} }, [['c'], my $other = mail()];
run($class->new, $group, 'a', 'b');
is(calls(), undef, 'geschuetzte Mail wird nicht erneut bearbeitet');
run($class->new, $group, 'a', 'b', 'c');
is_deeply(calls()->[0]->[3], ['c'], 'uebrige Empfaenger laufen im Original');

# Portal not configured: inert and reported.
$PMG::LinkProtect::CONFIG = '/nicht/vorhanden.json';
my $unset = mail();
run($class->new(defang_mode => 'linkprotect'), PMG::ModGroup->new([['a'], $unset]), 'a');
like($unset->bodyhandle->as_string, qr{^hxxps://}, 'ohne Konfiguration entschaerft');
like($PVE::SafeSyslog::LOG[-1], qr/^warning ID: .*nicht lesbar/, 'mit Warnung');

# API
is_deeply($class->properties->{'defang-mode'}->{enum}, ['hxxp', 'redirect', 'inert', 'linkprotect'], 'Modi in der API');
my $action = $class->new;
$action->update({ 'defang-mode' => 'linkprotect', 'mark-subject' => 1 });
is($action->{defang_mode}, 'linkprotect', 'Modus setzen');
is($action->{mark_subject}, 1, 'uebrige Werte setzt das Original');
$action->update({ 'defang-mode' => 'hxxp' });
is($action->{defang_mode}, 'hxxp', 'zurueck');
eval { $action->update({ 'defang-mode' => 'quatsch' }) };
like($@, qr/invalid/, 'unbekannter Modus abgelehnt');
done_testing;
