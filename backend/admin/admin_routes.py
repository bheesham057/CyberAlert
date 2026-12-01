from flask import Blueprint, jsonify, request
import serial_bridge
import json, time

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


# -------- USB: available ports --------
@admin_bp.route("/usb/ports", methods=["GET"])
def usb_ports():
    import serial.tools.list_ports
    ports = [{"device": p.device, "description": p.description}
             for p in serial.tools.list_ports.comports()]
    return jsonify({"status": "success", "ports": ports,
                    "connected": serial_bridge._serial is not None and serial_bridge._serial.is_open,
                    "active_port": serial_bridge._resolved_port})


# -------- USB: connect to a specific port --------
@admin_bp.route("/usb/connect", methods=["POST"])
def usb_connect():
    data = request.get_json(silent=True) or {}
    port = data.get("port", "").strip()
    if not port:
        return jsonify({"status": "error", "message": "port required"}), 400
    serial_bridge._resolve_port(force=True)
    serial_bridge._resolved_port = port
    serial_bridge._disconnect()
    ok = serial_bridge.connect_serial()
    return jsonify({"status": "success" if ok else "error",
                    "port": port, "connected": ok})


# -------- Send arbitrary command to ESP32 --------
@admin_bp.route("/command", methods=["POST"])
def send_cmd():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict) or "type" not in data:
        return jsonify({"status": "error", "message": "type required"}), 400
    ok = serial_bridge.send_command(data)
    return jsonify({"status": "success" if ok else "error", "sent": data})


# -------- Mode status --------
@admin_bp.route("/mode", methods=["GET"])
def get_mode():
    serial_bridge.send_command({"type": "MODE_STATUS"})
    time.sleep(0.3)
    return jsonify({"status": "success"})


# -------- WiFi scan --------
@admin_bp.route("/wifi/scan", methods=["POST"])
def wifi_scan():
    serial_bridge.send_command({"type": "WIFI_SCAN"})
    return jsonify({"status": "success", "note": "check bridge RX log for list"})


# -------- WiFi connect --------
@admin_bp.route("/wifi/connect", methods=["POST"])
def wifi_connect():
    data = request.get_json(silent=True) or {}
    ssid = data.get("ssid", "").strip()
    pwd  = data.get("password", "")
    if not ssid:
        return jsonify({"status": "error", "message": "ssid required"}), 400
    serial_bridge.send_command({"type": "WIFI_CONNECT", "ssid": ssid, "pass": pwd})
    return jsonify({"status": "success"})


# -------- WiFi off --------
@admin_bp.route("/wifi/off", methods=["POST"])
def wifi_off():
    serial_bridge.send_command({"type": "WIFI_OFF"})
    return jsonify({"status": "success"})


# -------- BT on/off --------
@admin_bp.route("/bt/<action>", methods=["POST"])
def bt_ctl(action):
    if action not in ("on", "off"):
        return jsonify({"status": "error", "message": "on/off only"}), 400
    serial_bridge.send_command({"type": f"BT_{action.upper()}"})
    return jsonify({"status": "success"})