"""Hostname checks for Red Hat VPN profile selection."""

from pathlib import Path

import pytest

from vpn_hosts import (
    connection_line_is_redhat_vpn,
    hostname_is_domain,
    nmconnection_is_redhat_vpn,
    text_contains_domain_host,
)


@pytest.mark.parametrize(
    "hostname",
    ["redhat.com", "ovpn.redhat.com", "ovpn-iad2.redhat.com", "a.b.redhat.com", "REDHAT.COM"],
)
def test_hostname_accepts_exact_domain_and_subdomains(hostname):
    """An exact domain and dotted subdomains are Red Hat hosts."""
    assert hostname_is_domain(hostname, "redhat.com") is True


@pytest.mark.parametrize(
    "hostname",
    [
        "evil-redhat.com",
        "notredhat.com",
        "redhat.com.attacker.net",
        "foo.redhat.com.attacker.net",
        "prefixredhat.com",
        None,
        "",
    ],
)
def test_hostname_rejects_lookalikes(hostname):
    """Lookalike names that merely contain the domain are not Red Hat hosts."""
    assert hostname_is_domain(hostname, "redhat.com") is False


@pytest.mark.parametrize(
    "text",
    [
        "ovpn-iad2.redhat.com",
        "ovpn.redhat.com",
        "redhat.com",
        "https://ovpn-iad2.redhat.com/path",
        "ovpn-brq.redhat.com:443:udp",
        "remote=ovpn-fab.redhat.com:443:udp",
        "dns-search=~.;redhat.com;",
        "verify-x509-name=name:ovpn.redhat.com",
        "OVPN-IAD2.REDHAT.COM",
        "user@ovpn.redhat.com",
        "https://user:pass@a.b.redhat.com:443/x",
        "https://evil.example@redhat.com",
    ],
)
def test_text_accepts_legitimate_hosts(text):
    """URLs and host tokens for redhat.com survive parsing."""
    assert text_contains_domain_host(text, "redhat.com") is True


@pytest.mark.parametrize(
    "text",
    [
        "evil-redhat.com",
        "notredhat.com",
        "redhat.com.attacker.net",
        "foo.redhat.com.attacker.net",
        "https://evil.example/path?q=redhat.com",
        "https://evil.example/redhat.com",
        "https://attacker.net/x.redhat.com",
        "https://redhat.com@evil.example",
        "prefixredhat.com",
        "",
        "vpn tun0",
        "http://[",
    ],
)
def test_text_rejects_lookalike_hosts(text):
    """Substring matches and unparsable URLs are not treated as Red Hat hosts."""
    assert text_contains_domain_host(text, "redhat.com") is False


def test_nmcli_line_keeps_legitimate_vpn_and_drops_lookalikes():
    """Active-connection rows match only when the host is under redhat.com."""
    legitimate = "ovpn-iad2.redhat.com  97d70663-6f36-44e5-8e5e-faa871424c73  vpn  tun0"
    lookalike = "evil-redhat.com  97d70663-6f36-44e5-8e5e-faa871424c73  vpn  tun0"
    attacker = "myvpn  97d70663-6f36-44e5-8e5e-faa871424c73  vpn  redhat.com.attacker.net"
    unnamed = "Red Hat Global VPN  22b01ce9-9ebf-4738-b4dc-097ed19c8dc4  vpn  tun0"

    assert connection_line_is_redhat_vpn(legitimate) is True
    assert connection_line_is_redhat_vpn(lookalike) is False
    assert connection_line_is_redhat_vpn(attacker) is False
    assert connection_line_is_redhat_vpn(unnamed) is False


def test_nmconnection_content_uses_parsed_remote():
    """Keyfiles match on the remote host, including the generated IAD2 profile."""
    generated = (
        Path(__file__).resolve().parents[1]
        / "src"
        / "vpn-profiles"
        / "generated"
        / "IAD2_97d70663-6f36-44e5-8e5e-faa871424c73.nmconnection"
    )
    assert nmconnection_is_redhat_vpn(generated.read_text(encoding="utf-8")) is True

    legitimate = "remote=ovpn.redhat.com\ndns-search=~.;redhat.com;\n"
    prefix_host = "remote=evil-redhat.com\n"
    nested_host = "remote=redhat.com.attacker.net\n"
    path_only = "remote=https://evil.example/redhat.com\n"

    assert nmconnection_is_redhat_vpn(legitimate) is True
    assert nmconnection_is_redhat_vpn(prefix_host) is False
    assert nmconnection_is_redhat_vpn(nested_host) is False
    assert nmconnection_is_redhat_vpn(path_only) is False
