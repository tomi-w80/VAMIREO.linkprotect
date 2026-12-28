import pytest

from app.security import decision, normalize_url, token_for, verify_token


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "//example.org",
        "https://good.org@evil.org/",
        "https://good.org\\@evil.org",
        "https://127.0.0.1",
        "https://2130706433",
        "https://0x7f.0.0.1",
        "https://[::1]",
        "https://good.org:8080/",
        "https://good.org%2f.evil.org",
        "https://bad.local",
        "https://example.org./",
        "https://example.org/%0a",
        "https://exa mple.org",
        "https://exämple.org",
    ],
)
def test_bad_urls(url):
    with pytest.raises(ValueError):
        normalize_url(url)


def test_url_and_signature():
    assert normalize_url("https://Example.org:443/a?secret=x")[0] == "https://example.org/a?secret=x"
    token = token_for("a" * 48, b"z" * 32)
    assert verify_token(token, b"z" * 32) == "a" * 48
    assert verify_token(token + "x", b"z" * 32) is None
    assert verify_token(token, b"y" * 32) is None
    assert verify_token("b" + token[1:], b"z" * 32) is None


def test_policy_deny_overrides():
    assert decision("good.org", "https", "approved", "deny") == "blocked"
    assert decision("good.org", "https", "denied", "allow") == "blocked"
    assert decision("good.org", "http", "approved", "allow") == "blocked"
    assert decision("good.org", "https", "new", None) == "review"
    assert decision("good.org", "https", "requested", None) == "requested"
    assert decision("good.org", "https", "approved", None) == "approved"
