"""Code shared by the app (main.py) and the background service (service/guard.py).

No kivy imports here: the service process has no UI.
Everything is stored as small JSON files in one data folder, so the app and the
service can talk to each other through files (settings.json, history.json).
"""
import json
import os
import re
import time

DEFAULT_BACKEND = "http://192.168.100.150:5000"
HOME_CC = "+92"          # country code used to recognise local numbers

DEFAULT_SETTINGS = {
    "sms_scan": False,        # auto-scan every incoming SMS
    "call_alert": False,      # warn about unknown / risky incoming calls
    "notify_safe": False,     # also notify when an SMS looks safe
    "backend_url": DEFAULT_BACKEND,
    "blocklist": [],          # numbers that are always High risk, e.g. ["+923001234567"]
}

_data_dir_override = None


# ---------------------------------------------------------------- storage
def set_data_dir(path):
    global _data_dir_override
    _data_dir_override = path


def data_dir():
    """Same folder in the app and in the service (Android files dir)."""
    if _data_dir_override:
        return _data_dir_override
    try:
        from jnius import autoclass
        service = autoclass("org.kivy.android.PythonService").mService
        if service is not None:
            return str(service.getFilesDir().getAbsolutePath())
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        if activity is not None:
            return str(activity.getFilesDir().getAbsolutePath())
    except Exception:
        pass
    path = os.path.join(os.path.expanduser("~"), ".cyberalert")
    os.makedirs(path, exist_ok=True)
    return path


def _path(name):
    return os.path.join(data_dir(), name)


def _read_json(name, default):
    try:
        with open(_path(name), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _write_json(name, data):
    """Atomic write so the other process never reads a half-written file."""
    try:
        tmp = _path(name) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(tmp, _path(name))
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- settings
def load_settings():
    saved = _read_json("settings.json", {})
    out = dict(DEFAULT_SETTINGS)
    if isinstance(saved, dict):
        out.update({k: v for k, v in saved.items() if k in DEFAULT_SETTINGS})
    return out


def update_setting(key, value):
    settings = load_settings()
    settings[key] = value
    _write_json("settings.json", settings)
    return settings


def backend_url():
    return (load_settings().get("backend_url") or DEFAULT_BACKEND).rstrip("/")


# ---------------------------------------------------------------- history
def load_history(limit=None):
    items = _read_json("history.json", [])
    if not isinstance(items, list):
        items = []
    return items[:limit] if limit else items


def add_history(source, text, result, level="info"):
    items = load_history()
    items.insert(0, {
        "time": time.strftime("%d %b %H:%M"),
        "source": source, "text": text, "result": result, "level": level,
    })
    _write_json("history.json", items[:200])


# ---------------------------------------------------------------- offline message check
# Used when the Flask server cannot be reached, so auto-scan still works.
_STRONG = [
    r"\botp\b", r"\bpin\b", r"password", r"\bcvv\b", r"verification code",
    r"verify (your|ur)", r"\bkyc\b", r"block(ed)?", r"suspend(ed)?", r"deactivat",
    r"lottery", r"jackpot", r"\bprize\b", r"winner", r"you (have )?won",
    r"\bclaim\b", r"\bbisp\b", r"ehsaas", r"arrest", r"legal action",
    r"bank account", r"credit card", r"send money", r"transfer",
]
_WEAK = [
    r"urgent", r"immediately", r"click", r"\blink\b", r"\bfree\b", r"offer",
    r"congratulation", r"reward", r"\bloan\b", r"limited time", r"last chance",
    r"jazzcash", r"easypaisa", r"expire",
]
_SHORTENERS = ("bit.ly", "tinyurl", "t.co/", "cutt.ly", "is.gd", "rb.gy", "goo.gl", "shorturl")
_URL_RE = re.compile(r"(https?://[^\s]+|www\.[^\s]+)", re.I)
_IP_URL_RE = re.compile(r"https?://\d{1,3}(\.\d{1,3}){3}", re.I)


def local_scan_message(text):
    """Returns (level, reasons). level is 'high', 'medium' or 'low'."""
    low = (text or "").lower()
    score, reasons = 0, []
    strong = [p for p in _STRONG if re.search(p, low)]
    weak = [p for p in _WEAK if re.search(p, low)]
    if strong:
        score += 2 * min(len(strong), 3)
        reasons.append("scam keywords")
    if weak:
        score += min(len(weak), 3)
    urls = _URL_RE.findall(low)
    if urls:
        score += 1
        reasons.append("contains a link")
        if any(s in low for s in _SHORTENERS):
            score += 2
            reasons.append("short link")
        if _IP_URL_RE.search(low):
            score += 3
            reasons.append("link to an IP address")
        if "http://" in low:
            score += 1
    level = "high" if score >= 5 else "medium" if score >= 3 else "low"
    return level, reasons


def level_from_backend(risk_level):
    text = str(risk_level or "").lower()
    if "high" in text:
        return "high"
    if "medium" in text:
        return "medium"
    return "low"


def scan_message(text):
    """Server first, offline check as fallback. Returns (level, source)."""
    try:
        import requests
        res = requests.post(f"{backend_url()}/api/scan/message",
                            json={"message": text}, timeout=6)
        data = res.json()
        if data.get("status") == "success":
            return level_from_backend(data.get("risk_level")), "server"
    except Exception:
        pass
    return local_scan_message(text)[0], "offline"


def scan_phone_online(number):
    """Returns 'Country - Network' text from the backend, or None."""
    try:
        import requests
        res = requests.post(f"{backend_url()}/api/scan/phone",
                            json={"phone": number}, timeout=4)
        data = res.json()
        if data.get("status") == "success":
            return f'{data.get("country", "Unknown")} - {data.get("network", "Unknown")}'
    except Exception:
        pass
    return None


# ---------------------------------------------------------------- call check
def normalize_number(raw):
    if not raw:
        return ""
    n = re.sub(r"[^\d+]", "", str(raw))
    if n.startswith("00"):
        n = "+" + n[2:]
    elif n.startswith("0"):
        n = HOME_CC + n[1:]
    return n


def classify_call(number, is_contact=None, blocklist=()):
    """number: normalized. is_contact: True / False / None (None = contacts not checked).
    Returns (level, reason)."""
    if not number:
        return "medium", "Hidden or private number"
    if number in [normalize_number(b) for b in blocklist]:
        return "high", "Number is in your block list"
    if is_contact:
        return "low", "Saved contact"
    if len(re.sub(r"\D", "", number)) <= 6:
        return "low", "Short service number"
    international = number.startswith("+") and not number.startswith(HOME_CC)
    if is_contact is None:
        if international:
            return "medium", "International number (contacts not checked)"
        return "low", "Local number (contacts not checked)"
    if international:
        return "high", "Unknown international number"
    return "medium", "Unknown caller"
