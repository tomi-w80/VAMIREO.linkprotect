#!/usr/bin/perl
use strict;
use warnings;
use FindBin;
use lib $FindBin::Bin;
use LinkProtect;
use JSON::PP;
# Read keys from root-owned JSON and target URL from stdin, not command line.
my $path = $ARGV[0] // '/etc/pmg/linkprotect.json';
open my $fh, '<', $path or die "Konfiguration nicht lesbar\n";
my $cfg = eval { decode_json(do { local $/; <$fh> }) };
close $fh;
die "Konfiguration ungueltig\n" unless ref($cfg) eq 'HASH';
my $url = <STDIN> // '';
chomp $url;
my $target = LinkProtect::register_url($cfg->{public_url}, $cfg->{gateway_key}, $url);
die "Registrierung fehlgeschlagen: Defang-Modus beibehalten\n" unless defined $target;
print "$target\n";
