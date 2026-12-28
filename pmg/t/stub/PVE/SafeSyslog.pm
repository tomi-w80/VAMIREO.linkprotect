package PVE::SafeSyslog;    # test stand-in
use strict;
use warnings;
use base 'Exporter';
our @EXPORT = qw(syslog);
our @LOG;
sub syslog { my ($level, $format, @args) = @_; push @LOG, "$level " . sprintf($format, @args); return }
1;
