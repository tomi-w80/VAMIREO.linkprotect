package LinkProtect;
use strict;
use warnings;
use HTTP::Tiny;
use JSON::PP;
# Pilot adapter: call only from test environment. On any failure undef.
sub register_url {
    my ($base, $key, $url) = @_;
    return undef unless defined $base && defined $key && defined $url;
    return undef unless $base =~ m{\Ahttps://[a-zA-Z0-9][a-zA-Z0-9.-]*(?::[0-9]{1,5})?\z};
    return undef unless $key =~ /\A[0-9a-f]{64}\z/;
    return undef unless length($url) <= 2048;
    # Disable ambient proxy and redirects; verify the TLS certificate.
    local @ENV{qw(http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY)} = (undef) x 6;
    my $http = HTTP::Tiny->new(verify_SSL => 1, timeout => 5, max_redirect => 0, max_size => 8192);
    my $res = eval { $http->post("$base/api/gateway/register", {
        headers => { 'Content-Type' => 'application/json', 'Authorization' => "Bearer $key" },
        content => encode_json({url => $url}),
    }) };
    return undef unless $res && $res->{status} == 201;
    my $data = eval { decode_json($res->{content}) };
    return undef unless ref($data) eq 'HASH';
    my $target = $data->{portal_url} // '';
    return undef unless $target =~ m{\A\Q$base\E/link\#token=[0-9a-f]{48}\.[0-9a-f]{64}\z};
    return $target;
}
1;
