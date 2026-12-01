from ipaddress import ip_address
import os
import re
from urllib.parse import urlsplit
import unicodedata
import requests


def check_url_reputation(urls):
    """Checks extracted URLs against Google Safe Browsing.

    The API key is read from a server-side environment variable.
    """
    api_key = os.getenv("GOOGLE_SAFE_BROWSING_API_KEY")

    if not api_key:
        return {
            "status": "not_configured",
            "matches": [],
            "message": "URL reputation service is not configured.",
        }

    if not urls:
        return {
            "status": "not_required",
            "matches": [],
            "message": "No URLs were found in the message.",
        }

    endpoint = "https://safebrowsing.googleapis.com/v4/" "threatMatches:find"

    payload = {
        "client": {"clientId": "cyberalert", "clientVersion": "1.0"},
        "threatInfo": {
            "threatTypes": [
                "MALWARE",
                "SOCIAL_ENGINEERING",
                "UNWANTED_SOFTWARE",
            ],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url} for url in urls[:20]],
        },
    }

    try:
        response = requests.post(
            endpoint, params={"key": api_key}, json=payload, timeout=10
        )

        response.raise_for_status()
        data = response.json()

        matches = data.get("matches", [])

        return {
            "status": "threat_found" if matches else "no_match",
            "matches": [
                {
                    "url": match.get("threat", {}).get("url", ""),
                    "threat_type": match.get("threatType", "UNKNOWN"),
                    "platform": match.get("platformType", "UNKNOWN"),
                }
                for match in matches
            ],
            "message": (
                "One or more URLs matched a known threat list."
                if matches
                else "No submitted URLs matched the checked threat lists."
            ),
        }

    except requests.Timeout:
        return {
            "status": "unavailable",
            "matches": [],
            "message": "URL reputation check timed out.",
        }

    except requests.RequestException:
        return {
            "status": "unavailable",
            "matches": [],
            "message": "URL reputation service could not be reached.",
        }

    except ValueError:
        return {
            "status": "unavailable",
            "matches": [],
            "message": "URL reputation service returned an invalid response.",
        }


def normalize_message(message):
    """Normalize text to catch some simple obfuscation techniques."""
    text = unicodedata.normalize("NFKC", message)

    # Remove invisible formatting characters
    text = "".join(
        char for char in text if unicodedata.category(char) != "Cf"
    )

    return text.lower()


def analyze_message(message):
    """Defensive, multi-signal message analysis.

    Uses local rules only. Does not connect to a threat intelligence database
    and does not prove a message is safe.
    """
    if not isinstance(message, str) or not message.strip():
        return {
            "status": "error",
            "message": "Please provide a message to analyze.",
        }

    if len(message) > 5000:
        return {
            "status": "error",
            "message": "Message exceeds the 5000 character limit.",
        }

    normalized = normalize_message(message)

    indicators = []
    urls_found = []
    score = 0
    detected_categories = set()

    def add_indicator(category, detail, evidence, points):
        nonlocal score

        # Avoid repeatedly scoring the same category
        if category in detected_categories:
            return

        detected_categories.add(category)
        score += points

        indicators.append(
            {
                "type": category,
                "detail": detail,
                "evidence": evidence[:160],
                "severity": (
                    "high"
                    if points >= 4
                    else "medium"
                    if points >= 2
                    else "low"
                ),
                "points": points,
            }
        )

    # ----------------------------------
    # 1. Credential and verification-code requests
    # ----------------------------------
    credential_patterns = [
        r"\b(send|share|give|provide|enter|submit)\b.{0,50}\b(otp|one time password|verification code|security code)\b",
        r"\b(otp|verification code|security code)\b.{0,50}\b(send|share|give|provide|reply|enter)\b",
        r"\b(send|share|provide|enter)\b.{0,50}\b(password|passcode|pin)\b",
        r"\b(password|passcode|pin)\b.{0,50}\b(send|share|provide|reply)\b",
    ]

    for pattern in credential_patterns:
        match = re.search(pattern, normalized)
        if match:
            add_indicator(
                "credential_request",
                "The message appears to request sensitive login or verification information.",
                match.group(),
                5,
            )
            break

    # ----------------------------------
    # 2. Urgency and pressure
    # ----------------------------------
    urgency_patterns = [
        r"\b(urgent|immediately|right now|act now|limited time)\b",
        r"\b(within \d+ minutes|expires today|last warning|final notice)\b",
        r"\b(do not delay|don't delay|respond immediately)\b",
    ]

    for pattern in urgency_patterns:
        match = re.search(pattern, normalized)
        if match:
            add_indicator(
                "urgency_pressure",
                "Urgent or pressure-based language may be encouraging a rushed decision.",
                match.group(),
                2,
            )
            break

    # ----------------------------------
    # 3. Account impersonation or threats
    # ----------------------------------
    account_patterns = [
        r"\b(account|bank profile|wallet)\b.{0,60}\b(suspended|blocked|locked|disabled|terminated)\b",
        r"\b(suspended|blocked|locked|disabled)\b.{0,60}\b(account|profile|wallet)\b",
        r"\b(unusual activity|unauthorized login|security alert|account problem)\b",
    ]

    for pattern in account_patterns:
        match = re.search(pattern, normalized)
        if match:
            add_indicator(
                "account_threat",
                "The message uses account-security claims that should be independently verified.",
                match.group(),
                3,
            )
            break

    # ----------------------------------
    # 4. Financial requests
    # ----------------------------------
    payment_patterns = [
        r"\b(send|transfer|pay|deposit)\b.{0,60}\b(money|cash|payment|fee|amount)\b",
        r"\b(pay|transfer|deposit)\b.{0,40}\b(now|immediately|urgently)\b",
        r"\b(bank account|card details|payment details)\b",
    ]

    for pattern in payment_patterns:
        match = re.search(pattern, normalized)
        if match:
            add_indicator(
                "financial_request",
                "The message contains a financial request or payment-related instruction.",
                match.group(),
                3,
            )
            break

    # ----------------------------------
    # 5. Unexpected prizes or rewards
    # ----------------------------------
    prize_patterns = [
        r"\b(you have won|you are winner|congratulations.{0,30}won)\b",
        r"\b(claim your prize|claim your reward|free gift|cash prize)\b",
        r"\b(lottery winner|selected winner|giveaway winner)\b",
    ]

    for pattern in prize_patterns:
        match = re.search(pattern, normalized)
        if match:
            add_indicator(
                "unexpected_reward",
                "The message claims an unexpected prize or reward.",
                match.group(),
                2,
            )
            break

    # ----------------------------------
    # 6. Extract and inspect URLs
    # ----------------------------------
    raw_urls = re.findall(
        r"(?:https?://|www\.)[^\s<>\"']+", message, re.IGNORECASE
    )

    # Remove common punctuation from the end of extracted URLs
    raw_urls = [url.rstrip(".,!?;:)]}") for url in raw_urls]

    urls_found = list(dict.fromkeys(raw_urls))

    if urls_found:
        add_indicator(
            "url_detected",
            "The message contains one or more web links. Their destinations should be checked.",
            ", ".join(urls_found[:3]),
            2,
        )

    known_shorteners = {
        "bit.ly",
        "tinyurl.com",
        "t.co",
        "is.gd",
        "cutt.ly",
        "shorturl.at",
        "rb.gy",
    }

    for raw_url in urls_found:
        candidate = raw_url

        if candidate.lower().startswith("www."):
            candidate = "https://" + candidate

        try:
            parsed = urlsplit(candidate)
            hostname = (parsed.hostname or "").lower()

            if not hostname:
                continue

            # URL shortener detection
            if hostname in known_shorteners:
                add_indicator(
                    "shortened_url",
                    "A URL-shortening service hides the final destination.",
                    raw_url,
                    3,
                )

            # IP address instead of a normal domain
            try:
                ip_address(hostname)
                add_indicator(
                    "ip_address_url",
                    "The link uses a direct IP address instead of a normal domain name.",
                    raw_url,
                    3,
                )
            except ValueError:
                pass

            # Internationalized domain / punycode
            if hostname.startswith("xn--") or ".xn--" in hostname:
                add_indicator(
                    "punycode_domain",
                    "The domain uses an internationalized encoding that deserves extra scrutiny.",
                    hostname,
                    2,
                )

            # Username/password section inside a URL
            if parsed.username or parsed.password:
                add_indicator(
                    "misleading_url_structure",
                    "The URL contains an unusual user-information section.",
                    raw_url,
                    3,
                )

        except (ValueError, UnicodeError):
            add_indicator(
                "url_parse_issue",
                "A link could not be parsed normally and should be checked carefully.",
                raw_url,
                2,
            )

    # ----------------------------------
    # 7. External URL reputation check
    # ----------------------------------
    url_reputation = check_url_reputation(urls_found)

    if url_reputation["status"] == "threat_found":
        matched_urls = [item["url"] for item in url_reputation["matches"]]

        add_indicator(
            "known_url_threat",
            "A submitted URL matched a known threat entry.",
            ", ".join(matched_urls[:3]),
            8,
        )

    # ----------------------------------
    # 8. Risk classification
    # ----------------------------------
    if score >= 7:
        risk_level = "High"
    elif score >= 3:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    # ----------------------------------
    # 9. Recommendations
    # ----------------------------------
    recommendations = [
        "Verify the sender using an official contact method.",
        "Never share passwords, PINs or one-time verification codes.",
        "Do not open unexpected links until their destination is verified.",
        "Do not send money based only on an unexpected message.",
    ]

    if "credential_request" in detected_categories:
        recommendations.insert(
            0, "Do not provide the requested password, PIN or verification code."
        )

    if (
        "shortened_url" in detected_categories
        or "ip_address_url" in detected_categories
    ):
        recommendations.insert(
            0,
            "Avoid opening the suspicious link. Verify the destination independently.",
        )

    return {
        "status": "success",
        "risk_level": risk_level,
        "risk_score": score,
        "indicators": indicators,
        "urls_found": urls_found,
        "recommendations": recommendations,
        "analysis_type": "Multi-signal local heuristic analysis",
        "warning": (
            "This is a rule-based assessment, not proof that a message "
            "is safe or malicious. New and carefully disguised scams may "
            "not be detected."
        ),
    }