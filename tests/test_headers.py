import pytest


@pytest.mark.parametrize("path", ["/", "/api/bank/health", "/api/cases"])
def test_security_headers_are_set(http, path):
    headers = http.get(path).headers
    policy = headers["content-security-policy"]
    assert "default-src 'self'" in policy
    assert "frame-ancestors 'none'" in policy
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert headers["referrer-policy"] == "no-referrer"


def test_the_server_version_is_hidden(http):
    assert not any(char.isdigit() for char in http.get("/").headers.get("server", ""))


def test_unknown_paths_are_not_served(http):
    assert http.get("/api/accounts/100000000001").status_code == 404
