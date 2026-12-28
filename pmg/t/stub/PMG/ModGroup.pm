package PMG::ModGroup;    # test stand-in: groups are given explicitly
use strict;
use warnings;
sub new { my ($class, @groups) = @_; return bless { groups => \@groups }, $class }

sub subgroups {
    my ($self, $targets) = @_;
    my %wanted = map { $_ => 1 } @$targets;
    return [grep { grep { $wanted{$_} } @{ $_->[0] } } @{ $self->{groups} }];
}
1;
