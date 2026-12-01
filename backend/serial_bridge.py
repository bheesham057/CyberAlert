"""
CyberAlert Serial Bridge (AUTO-PORT)
====================================
Database (security_alerts) -> USB Serial (auto-detected ESP32) -> ESP32

Port resolution order:
  1. Environment variable CYBERALERT_SERIAL_PORT (agar set ho)
  2. Auto-detect by USB chip description (CP210x / CH340 / CH341 / FTDI)
  3. Agar sirf aik hi COM port maujood ho -> wohi use karo
  4. Warna fail (list print ho gi)
"""

import json
import os
import threading
import time

import serial
import serial.tools.list_ports

from database.db import get_connection

# ------------------------------------------------------------------
# CONFIG
# ------------------------------------------------------------------
BAUD_RATE = 115200

POLL_INTERVAL_SEC   = 1.5
HEARTBEAT_EVERY_SEC = 10
RECONNECT_DELAY_SEC = 3

# ESP32 USB-UART bridge chips ke known keywords (lowercase)
ESP32_USB_KEYWORDS = (
    "cp210", "cp2102", "cp210x",
    "ch340", "ch341", "ch34x",
    "silicon labs",
    "usb to uart", "usb-serial", "usb serial",
    "ft232", "ftdi",
    "espressif",
)

# ------------------------------------------------------------------
# INTERNAL STATE
# ------------------------------------------------------------------
_serial: serial.Serial | None = None
_lock = threading.Lock()
_last_alert_id = 0
_started = False
_resolved_port: str | None = None   # cached auto-detected port


# ------------------------------------------------------------------
# PORT AUTO-DETECTION
# ------------------------------------------------------------------
def list_ports() -> str:
    """Debug helper."""
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        return "(no serial ports found)"
    return ", ".join(f"{p.device} ({p.description})" for p in ports)


def autodetect_port() -> str | None:
    """
    ESP32 ka serial port dhoondein.
    Priority:
      1. ENV var CYBERALERT_SERIAL_PORT
      2. Keyword match on description/hwid
      3. Sirf aik port ho toh wohi
    """
    # 1) ENV var override
    env_port = os.environ.get("CYBERALERT_SERIAL_PORT")
    if env_port:
        print(f"[Bridge] Using ENV port: {env_port}")
        return env_port

    ports = list(serial.tools.list_ports.comports())
    if not ports:
        print("[Bridge] No COM ports found.")
        return None

    # 2) Keyword match
    for p in ports:
        desc = (p.description or "").lower()
        hwid = (p.hwid or "").lower()
        if any(k in desc or k in hwid for k in ESP32_USB_KEYWORDS):
            print(f"[Bridge] Auto-detected ESP32 on {p.device} ({p.description})")
            return p.device

    # 3) Sirf aik port ho toh wohi
    if len(ports) == 1:
        print(f"[Bridge] Only one port found, using {ports[0].device}")
        return ports[0].device

    # 4) Fail
    print(f"[Bridge] Could not auto-detect ESP32. Available: {list_ports()}")
    print("[Bridge] Set CYBERALERT_SERIAL_PORT env var to pick manually.")
    return None


def _resolve_port(force: bool = False) -> str | None:
    """Get port; re-detect if connection fails or force=True."""
    global _resolved_port
    if force or _resolved_port is None:
        _resolved_port = autodetect_port()
    return _resolved_port


# ------------------------------------------------------------------
# SERIAL CONNECTION
# ------------------------------------------------------------------
def connect_serial() -> bool:
    """Open port (auto-detected). Returns True on success."""
    global _serial

    if _serial is not None and _serial.is_open:
        return True

    port = _resolve_port()
    if not port:
        return False

    try:
        _serial = serial.Serial(port, BAUD_RATE, timeout=1)
        time.sleep(2)  # ESP32 resets after open
        _drain_rx(prefix="[Bridge RX startup]")
        print(f"[Bridge] Connected to {port} @ {BAUD_RATE}")
        return True
    except FileNotFoundError:
        print(f"[Bridge] Port {port} vanished. Re-detecting...")
        _serial = None
        _resolve_port(force=True)
        return False
    except PermissionError:
        print(f"[Bridge] {port} busy. Close Arduino Serial Monitor / other tools.")
        _serial = None
        return False
    except Exception as e:
        print(f"[Bridge] Serial connect failed ({port}): {e}")
        _serial = None
        return False


def _disconnect():
    global _serial
    try:
        if _serial and _serial.is_open:
            _serial.close()
    except Exception:
        pass
    _serial = None


def _drain_rx(prefix: str = "[Bridge RX]"):
    """Read all pending lines (non-blocking)."""
    if _serial is None or not _serial.is_open:
        return
    try:
        while _serial.in_waiting:
            line = _serial.readline().decode(errors="ignore").strip()
            if line:
                print(f"{prefix} {line}")
    except Exception:
        pass


# ------------------------------------------------------------------
# SEND
# ------------------------------------------------------------------
def send_command(payload: dict) -> bool:
    """Send one JSON line to ESP32. Auto-reconnect + re-detect if needed."""
    global _serial

    if _serial is None or not _serial.is_open:
        if not connect_serial():
            return False

    line = json.dumps(payload) + "\n"
    try:
        with _lock:
            _serial.write(line.encode("utf-8"))
        print(f"[Bridge TX] {line.strip()}")
        return True
    except Exception as e:
        print(f"[Bridge] Write failed: {e}")
        _disconnect()
        return False


# ------------------------------------------------------------------
# DB POLLING
# ------------------------------------------------------------------
def _map_risk(raw: str | None) -> str:
    if not raw:
        return "Unknown"
    r = raw.strip().lower()
    if r == "high":
        return "High"
    if r == "medium":
        return "Medium"
    if r in ("low", "no obvious indicators"):
        return "Low"
    return "Unknown"


def _fetch_new_alerts():
    global _last_alert_id
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, alert_type, message, risk_level, phone_number
            FROM security_alerts
            WHERE id > ?
            ORDER BY id ASC
        """, (_last_alert_id,))
        rows = cur.fetchall()

        if _last_alert_id == 0 and rows:
            _last_alert_id = rows[-1]["id"]
            print(f"[Bridge] Initialised at alert id {_last_alert_id} (skipping backlog)")
            return []

        return rows
    except Exception as e:
        print(f"[Bridge] DB read error: {e}")
        return []
    finally:
        if conn:
            conn.close()


# ------------------------------------------------------------------
# WATCHER THREAD
# ------------------------------------------------------------------
def _watch_alerts():
    global _last_alert_id

    last_heartbeat = 0.0
    print("[Bridge] Alert watcher started")

    while True:
        try:
            if _serial is None or not _serial.is_open:
                connect_serial()

            _drain_rx()

            rows = _fetch_new_alerts()
            for row in rows:
                risk = _map_risk(row["risk_level"])
                phone = row["phone_number"] or ""
                payload = {
                    "type": "ALERT",
                    "risk": risk,
                    "message": (row["message"] or "")[:60],
                    "phone_number": phone,
                }
                send_command(payload)
                _last_alert_id = row["id"]
                time.sleep(0.2)
                _drain_rx()

            now = time.time()
            if now - last_heartbeat >= HEARTBEAT_EVERY_SEC:
                last_heartbeat = now
                send_command({"type": "PING"})

        except Exception as e:
            print(f"[Bridge] Watcher error: {e}")

        time.sleep(POLL_INTERVAL_SEC)


# ------------------------------------------------------------------
# PUBLIC API
# ------------------------------------------------------------------
def start_bridge():
    global _started
    if _started:
        print("[Bridge] Already running, skipping duplicate start.")
        return
    _started = True
    connect_serial()
    t = threading.Thread(target=_watch_alerts, daemon=True, name="SerialBridge")
    t.start()
    print("[Bridge] Background thread launched")


def stop_bridge():
    global _started
    _started = False
    _disconnect()
    print("[Bridge] Stopped")


# ------------------------------------------------------------------
# STANDALONE TEST
# ------------------------------------------------------------------
if __name__ == "__main__":
    print(f"[Bridge] Ports available: {list_ports()}")
    detected = _resolve_port()
    print(f"[Bridge] Resolved port: {detected}")
    try:
        start_bridge()
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_bridge()