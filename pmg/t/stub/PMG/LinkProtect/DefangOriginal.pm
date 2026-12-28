package PMG::RuleDB::Defang;    # test stand-in for the Defang action of the gateway
use strict;
use warnings;
use PMG::Utils;
use PMG::RuleDB::Object;
our @CALLS;
sub new { my ($class, %attr) = @_; return bless { defang_mode => 'hxxp', subject_tag => '[GEPRUEFT]', %attr }, $class }
sub otype { return 4010 }
sub execute { my ($self, @args) = @_; push @CALLS, \@args; return }
sub short_desc { return 'original' }
sub properties { return { 'defang-mode' => { type => 'string', enum => ['hxxp', 'redirect'] } } }

sub update {
    my ($self, $param) = @_;
    if (defined(my $mode = $param->{'defang-mode'})) {
        die "invalid defang-mode\n" if $mode !~ /^(?:hxxp|redirect)$/;
        $self->{defang_mode} = $mode;
    }
    $self->{mark_subject} = $param->{'mark-subject'} if defined $param->{'mark-subject'};
    return;
}
1;
