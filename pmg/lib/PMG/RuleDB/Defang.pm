package PMG::RuleDB::Defang;

# VAMIREO.linkprotect: adds the modes "linkprotect" and "inert" to the Defang action
# that is already part of this gateway. The original file is loaded unchanged, and
# rules that use its modes keep running its code.
#
#   linkprotect  links lead to the portal; without a portal address they become inert
#   inert        all links become inert, no connection to the portal

use strict;
use warnings;
use Encode ();
use MIME::Words ();

use PVE::SafeSyslog;

use PMG::Utils;

require PMG::LinkProtect::DefangOriginal;
require PMG::LinkProtect;

my %NEW_MODE = (
    linkprotect => 'protect links (VAMIREO.linkprotect portal, else inert)',
    inert => 'make links inert (VAMIREO.linkprotect)',
);
my %original = map { $_ => __PACKAGE__->can($_) || die "Defang-Original ohne $_\n" }
    qw(execute short_desc properties update);

no warnings 'redefine';

*execute = sub {
    my ($self, $queue, $ruledb, $mod_group, $targets, $msginfo, $vars, @rest) = @_;

    # One entity per group of recipients that got the same content so far.
    my $groups = $mod_group->subgroups($targets) // [];
    my @open = grep { !$_->[1]->{PMX_linkprotect} } @$groups;
    return if !@open; # already protected by an earlier rule

    my $mode = $self->{defang_mode} // '';
    if (!$NEW_MODE{$mode}) {
        my $left = @open == @$groups ? $targets : [map { @{ $_->[0] } } @open];
        return $original{execute}->($self, $queue, $ruledb, $mod_group, $left, $msginfo, $vars, @rest);
    }

    my $rule = Encode::encode('UTF-8', $vars->{RULE} // 'unknown');
    for my $group (@open) {
        my $entity = $group->[1];
        # Dies only if the mail cannot be taken apart at all: PMG then defers it.
        my $result = PMG::LinkProtect::protect($entity, $mode eq 'inert');
        syslog(
            $result->{error} ? 'warning' : 'info',
            "%s: linkprotect: %d links protected, %d made inert (rule: %s)%s",
            $queue->{logid}, $result->{links}, $result->{inert}, $rule,
            $result->{error} ? " - $result->{error}" : '',
        );
        tag_subject($self, $entity) if $result->{changed} && $self->{mark_subject};
    }
    return;
};

sub tag_subject {
    my ($self, $entity) = @_;
    my $tag = $self->{subject_tag} // '';
    my $subject = $entity->head->get('subject');
    $subject = defined($subject) ? PMG::Utils::decode_rfc1522($subject) : '';
    $subject =~ s/\s+\z//;
    return if $tag eq '' || $subject =~ /\Q$tag\E/;
    $entity->head->replace(
        'subject',
        MIME::Words::encode_mimeword(Encode::encode('UTF-8', "$tag $subject"), 'B', 'UTF-8'),
    );
}

*short_desc = sub {
    my ($self) = @_;
    return $NEW_MODE{ $self->{defang_mode} // '' } // $original{short_desc}->($self);
};

*properties = sub {
    my $properties = $original{properties}->(@_);
    my $enum = $properties->{'defang-mode'}->{enum};
    push @$enum, grep { my $mode = $_; !grep { $_ eq $mode } @$enum } sort keys %NEW_MODE;
    return $properties;
};

*update = sub {
    my ($self, $param) = @_;
    my %rest = %$param;
    my $mode = $rest{'defang-mode'};
    delete $rest{'defang-mode'} if defined($mode) && $NEW_MODE{$mode};
    $original{update}->($self, \%rest);
    $self->{defang_mode} = $mode if defined($mode) && $NEW_MODE{$mode};
};

1;
