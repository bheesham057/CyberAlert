
import re
import ipaddress
from urllib.parse import urlparse


SUSPICIOUS_PHRASES = [
    "verify your account",
    "account suspended",
    "claim your prize",
    "send otp",
    "enter your password",
    "free gift",
    "urgent action",
    "payment required"
]


def analyze_qr_content(content):

    if not isinstance(content, str) or not content.strip():
        return {
            "status": "error",
            "message": "No QR content was provided."
        }

    content = content.strip()

    if len(content) > 10000:
        return {
            "status": "error",
            "message": "QR content is too long."
        }

    indicators = []
    content_lower = content.lower()

    # Detect URLs
    urls = re.findall(
        r'https?://[^\s]+|www\.[^\s]+',
        content,
        re.IGNORECASE
    )

    # Analyze detected URLs
    for url in urls:

        normalized_url = url

        if normalized_url.lower().startswith("www."):
            normalized_url = "https://" + normalized_url

        try:
            parsed = urlparse(normalized_url)
            hostname = parsed.hostname

            if (
                parsed.scheme not in ("http", "https")
                or not hostname
                or not parsed.netloc
            ):
                raise ValueError("Invalid URL")

            # Detect insecure HTTP
            if parsed.scheme == "http":
                indicators.append({
                    "type": "insecure_connection",
                    "detail": "A QR link uses HTTP instead of HTTPS."
                })

            # Detect IP address links
            try:
                ipaddress.ip_address(hostname)
                indicators.append({
                    "type": "ip_address",
                    "detail": "The QR link uses an IP address."
                })
            except ValueError:
                pass

        except ValueError:
            indicators.append({
                "type": "invalid_link",
                "detail": "A detected link has an invalid format."
            })

    # Report detected URLs without treating their presence as risk
    if urls:
        indicators.append({
            "type": "url_detected",
            "detail": "The QR content contains a website link.",
            "count": len(urls)
        })

    # Detect suspicious phrases
    for phrase in SUSPICIOUS_PHRASES:
        if phrase in content_lower:
            indicators.append({
                "type": "suspicious_language",
                "detail": f"Suspicious phrase detected: {phrase}"
            })

    # Exclude informational URL detection from risk calculation
    risk_indicators = [
        item for item in indicators
        if item["type"] != "url_detected"
    ]

    if len(risk_indicators) >= 3:
        risk_level = "High"
    elif len(risk_indicators) >= 1:
        risk_level = "Medium"
    else:
        risk_level = "No obvious indicators"

    return {
        "status": "success",
        "content_type": "URL" if urls else "Text",
        "risk_level": risk_level,
        "urls_found": urls,
        "indicators": indicators,
        "analysis_type": "Local heuristic analysis",
        "warning": (
            "This analysis does not confirm whether QR content "
            "is safe or malicious. Do not open unfamiliar links."
        )
    }
