"""Identify Red Hat VPN hosts without matching lookalike names."""

import re
from urllib.parse import urlparse

REDHAT_DOMAIN = "redhat.com"

# A URL, or a dotted hostname with an optional numeric port.
_HOST_TOKEN_RE = re.compile(
    r"[A-Za-z][A-Za-z0-9+.-]*://[^\s'\"<>]+"
    r"|"
    r"(?<![A-Za-z0-9.-])"
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+"
    r"[A-Za-z]{2,}"
    r"(?::\d+)?"
)


def hostname_is_domain(hostname: str | None, domain: str | None) -> bool:
    """Return True when hostname is domain or a subdomain of domain."""
    if not hostname or not domain:
        return False
    host = hostname.rstrip(".").lower()
    allowed = domain.lower().rstrip(".")
    return host == allowed or host.endswith("." + allowed)


def text_contains_domain_host(text: str | None, domain: str) -> bool:
    """Return True when text contains a URL or host for domain or its subdomains.

    Each candidate is parsed with urllib.parse.urlparse. The hostname must be
    the allowed domain or end with '.' plus that domain.
    """
    if not text:
        return False
    for match in _HOST_TOKEN_RE.finditer(text):
        token = match.group(0).rstrip(".,);]")
        candidate = token if "://" in token else "//" + token
        try:
            parsed = urlparse(candidate)
        except ValueError:
            continue
        if hostname_is_domain(parsed.hostname, domain):
            return True
    return False


def connection_line_is_redhat_vpn(line: str) -> bool:
    """Return True when an nmcli row is an active Red Hat VPN connection."""
    return "vpn" in line.lower() and text_contains_domain_host(line, REDHAT_DOMAIN)


def nmconnection_is_redhat_vpn(content: str) -> bool:
    """Return True when a NetworkManager keyfile is a Red Hat VPN profile."""
    return text_contains_domain_host(content, REDHAT_DOMAIN)
