package PMG::Utils;    # test stand-in
use strict;
use warnings;
use Encode ();
use MIME::Words ();
sub decode_rfc1522 {
    my ($text) = @_;
    return join '', map { $_->[1] ? Encode::decode($_->[1], $_->[0]) : $_->[0] } MIME::Words::decode_mimewords($text);
}
1;
