
import re
import ipaddress
from urllib.parse import urlparse
from difflib import SequenceMatcher


KNOWN_DOMAINS = [
    "google.com",
    "facebook.com",
    "microsoft.com",
    "paypal.com",
    "amazon.com",
    "apple.com",
    "youtube.com"
]

SUSPICIOUS_TERMS = [
    "login",
    "verify",
    "account",
    "secure",
    "update",
    "password",
    "wallet",
    "free",
    "gift",
    "claim"
]


def analyze_website(url):

    if not isinstance(url, str) or not url.strip():
        return {
            "status": "error",
            "message": "Please provide a website URL."
        }

    url = url.strip()

    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
        url = "https://" + url

    try:
        parsed = urlparse(url)
        hostname = parsed.hostname

        if (
            parsed.scheme not in ("http", "https")
            or not hostname
            or not parsed.netloc
            or any(char.isspace() for char in url)
            or not re.fullmatch(r"[A-Za-z0-9.-]+", hostname)
        ):
            raise ValueError("Invalid URL")

        _ = parsed.port

        if "." not in hostname:
            raise ValueError("Invalid domain")

        if len(hostname) > 253:
            raise ValueError("Domain is too long")

    except ValueError:
        return {
            "status": "error",
            "message": "Invalid website URL."
        }

    hostname = hostname.lower().rstrip(".")
    domain_parts = hostname.split(".")
    indicators = []

    # HTTPS indicator
    if parsed.scheme == "https":
        https_status = "HTTPS scheme present"
    else:
        https_status = "No HTTPS scheme"
        indicators.append({
            "type": "connection",
            "detail": "The URL uses HTTP instead of HTTPS."
        })

    # IP address indicator
    try:
        ipaddress.ip_address(hostname)
        indicators.append({
            "type": "ip_address",
            "detail": "The website uses an IP address instead of a domain name."
        })
    except ValueError:
        pass

    # Suspicious URL terms
    for term in SUSPICIOUS_TERMS:
        if term in hostname:
            indicators.append({
                "type": "suspicious_term",
                "detail": f"Suspicious term found in domain: {term}"
            })

    # Excessive subdomains
    if len(domain_parts) > 4:
        indicators.append({
            "type": "domain_structure",
            "detail": "The domain contains many subdomain sections."
        })

    # Lookalike domain comparison
    lookalike_matches = []
    comparison_hostname = hostname.removeprefix("www.")

    for known_domain in KNOWN_DOMAINS:
        similarity = SequenceMatcher(
            None,
            comparison_hostname,
            known_domain
        ).ratio()

        if comparison_hostname != known_domain and similarity >= 0.90:
            lookalike_matches.append(known_domain)

    if lookalike_matches:
        indicators.append({
            "type": "lookalike_domain",
            "detail": "The domain resembles a commonly known domain.",
            "possible_impersonation": lookalike_matches
        })

    # Risk classification
    if len(indicators) >= 3:
        risk_level = "High"
    elif len(indicators) >= 1:
        risk_level = "Medium"
    else:
        risk_level = "No obvious indicators"

    return {
        "status": "success",
        "submitted_url": url,
        "domain": hostname,
        "https_status": https_status,
        "risk_level": risk_level,
        "indicators": indicators,
        "analysis_type": "Local heuristic analysis",
        "threat_database": "Not connected",
        "warning": (
            "This analysis does not confirm whether a website "
            "is safe or malicious. HTTPS alone does not prove trustworthiness."
        )
    }
