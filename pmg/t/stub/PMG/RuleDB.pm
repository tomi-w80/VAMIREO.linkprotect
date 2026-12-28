package PMG::RuleDB;    # test stand-in with the circular loading of the gateway
use strict;
use warnings;
use PMG::RuleDB::Object;
use PMG::RuleDB::Defang;
sub get_object { return PMG::RuleDB::Defang->new if $_[1] == PMG::RuleDB::Defang::otype; return }
1;
