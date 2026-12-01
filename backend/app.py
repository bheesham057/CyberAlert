from pathlib import Path
import json
import socket
import re


from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from zeroconf import ServiceInfo, Zeroconf
from admin.admin_routes import admin_bp

from database.db import initialize_database, get_connection
from scanners.message_scanner import analyze_message
from scanners.website_scanner import analyze_website
from scanners.qr_scanner import analyze_qr_content
from scanners.phone_scanner import analyze_phone_number


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = Flask(__name__)
# admin_bp is registered in the admin_routes.py file, so we don't need to register it here again.
app.register_blueprint(admin_bp)
CORS(app)

initialize_database()

_mdns_zc = None


def start_mdns():
    global _mdns_zc
    try:
        hostname = socket.gethostname()
        ip = socket.gethostbyname(hostname)
        info = ServiceInfo(
            "_http._tcp.local.",
            "cyberalert._http._tcp.local.",
            addresses=[socket.inet_aton(ip)],
            port=5000,
            server="cyberalert.local.",
            properties={"path": "/"},
        )
        _mdns_zc = Zeroconf()
        _mdns_zc.register_service(info)
        print(f"[mDNS] http://cyberalert.local:5000 -> {ip}")
    except Exception as e:
        print(f"[mDNS] Failed: {e}")


def save_security_alert(alert_type, message, risk_level, phone_number=None):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO security_alerts
            (alert_type, message, risk_level, phone_number)
            VALUES (?, ?, ?, ?)
        """, (alert_type, message, risk_level, phone_number))
        connection.commit()
    finally:
        connection.close()


# ==========================================
# FRONTEND ROUTES
# ==========================================

@app.route("/", methods=["GET"])
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.route("/admin", methods=["GET"])
def admin_panel():
    return send_from_directory(FRONTEND_DIR, "admin.html")

@app.route("/<path:filename>", methods=["GET"])
def serve_frontend(filename):
    if filename == "api" or filename.startswith("api/"):
        return jsonify({
            "status": "error",
            "message": "API endpoint not found."
        }), 404
    return send_from_directory(FRONTEND_DIR, filename)


# ==========================================
# HEALTH CHECK
# ==========================================

@app.route("/api/health", methods=["GET"])
def health():
    connection = None
    try:
        connection = get_connection()
        connection.execute("SELECT 1")
        return jsonify({
            "status": "healthy",
            "backend": "online",
            "database": "connected"
        }), 200
    except Exception:
        return jsonify({
            "status": "error",
            "backend": "online",
            "database": "disconnected"
        }), 500
    finally:
        if connection:
            connection.close()


# ==========================================
# MESSAGE SCANNER
# ==========================================

@app.route("/api/scan/message", methods=["POST"])
def scan_message():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"status": "error", "message": "Please send valid JSON data."}), 400

    message = data.get("message")
    if not isinstance(message, str) or not message.strip():
        return jsonify({"status": "error", "message": "Please provide a message to analyze."}), 400

    if len(message) > 10000:
        return jsonify({"status": "error", "message": "Message is too long."}), 400

    result = analyze_message(message)
    if result.get("status") == "error":
        return jsonify(result), 400

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO scan_history
            (scan_type, input_data, risk_level, result)
            VALUES (?, ?, ?, ?)
        """, ("Message", "[Content not stored]", result["risk_level"], json.dumps(result)))
        result["scan_id"] = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()

    save_security_alert(
        "Message Scanner",
        f"Message scan completed. Risk level: {result['risk_level']}",
        result["risk_level"]
    )

    return jsonify(result), 200


# ==========================================
# WEBSITE SCANNER
# ==========================================

@app.route("/api/scan/website", methods=["POST"])
def scan_website():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"status": "error", "message": "Please send valid JSON data."}), 400

    website_url = data.get("url")
    if not isinstance(website_url, str) or not website_url.strip():
        return jsonify({"status": "error", "message": "Please provide a website URL."}), 400

    if len(website_url) > 2048:
        return jsonify({"status": "error", "message": "Website URL is too long."}), 400

    result = analyze_website(website_url)
    if result.get("status") == "error":
        return jsonify(result), 400

    stored_result = result.copy()
    stored_result["submitted_url"] = "[URL not stored]"

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO scan_history
            (scan_type, input_data, risk_level, result)
            VALUES (?, ?, ?, ?)
        """, ("Website", "[URL not stored]", result["risk_level"], json.dumps(stored_result)))
        result["scan_id"] = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()

    save_security_alert(
        "Website Scanner",
        f"Website scan completed. Risk: {result['risk_level']}",
        result["risk_level"]
    )

    return jsonify(result), 200


# ==========================================
# QR SCANNER
# ==========================================

@app.route("/api/scan/qr", methods=["POST"])
def scan_qr():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"status": "error", "message": "Please send valid JSON data."}), 400

    content = data.get("content")
    if not isinstance(content, str) or not content.strip():
        return jsonify({"status": "error", "message": "Please provide QR content to analyze."}), 400

    if len(content) > 10000:
        return jsonify({"status": "error", "message": "QR content is too long."}), 400

    result = analyze_qr_content(content)
    if result.get("status") == "error":
        return jsonify(result), 400

    stored_result = result.copy()
    if stored_result.get("urls_found"):
        stored_result["urls_found"] = ["[URL not stored]"]

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO scan_history
            (scan_type, input_data, risk_level, result)
            VALUES (?, ?, ?, ?)
        """, ("QR Code", "[QR content not stored]", result["risk_level"], json.dumps(stored_result)))
        result["scan_id"] = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()

    save_security_alert(
        "QR Scanner",
        f"QR scan completed. Risk: {result['risk_level']}",
        result["risk_level"]
    )

    return jsonify(result), 200


# ==========================================
# PHONE CHECKER
# ==========================================

@app.route("/api/scan/phone", methods=["POST"])
def scan_phone():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"status": "error", "message": "Please send valid JSON data."}), 400

    phone = data.get("phone")
    if not isinstance(phone, str) or not phone.strip():
        return jsonify({"status": "error", "message": "Please provide a phone number."}), 400

    phone = phone.strip()
    if len(phone) > 30:
        return jsonify({"status": "error", "message": "Phone number input is too long."}), 400

    result = analyze_phone_number(phone)
    if result.get("status") == "error":
        return jsonify(result), 400

    stored_result = result.copy()
    stored_result["formatted_number"] = "[Phone number not stored]"

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO scan_history
            (scan_type, input_data, risk_level, result)
            VALUES (?, ?, ?, ?)
        """, ("Phone", "[Phone number not stored]", "Not assessed", json.dumps(stored_result)))
        result["scan_id"] = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()

    save_security_alert(
        "Phone Scanner",
        f"Phone scan completed. Number: {result.get('formatted_number', 'N/A')}",
        "Not assessed",
        phone_number=result.get("formatted_number")
    )

    return jsonify(result), 200


# ==========================================
# SCAN HISTORY
# ==========================================

@app.route("/api/history", methods=["GET"])
def get_scan_history():
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, scan_type, risk_level, created_at
            FROM scan_history
            ORDER BY id DESC LIMIT 50
        """)
        records = cursor.fetchall()
        history = [
            {
                "scan_id": record["id"],
                "scan_type": record["scan_type"],
                "risk_level": record["risk_level"],
                "created_at": record["created_at"]
            }
            for record in records
        ]
        return jsonify({
            "status": "success",
            "total_scans": len(history),
            "history": history
        }), 200
    except Exception:
        app.logger.exception("Scan history error")
        return jsonify({"status": "error", "message": "Unable to retrieve scan history."}), 500
    finally:
        if connection:
            connection.close()


# ==========================================
# DASHBOARD STATS
# ==========================================

@app.route("/api/dashboard/stats", methods=["GET"])
def dashboard_stats():
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) AS total FROM scan_history")
        total_scans = cursor.fetchone()["total"]

        cursor.execute("SELECT scan_type, COUNT(*) AS total FROM scan_history GROUP BY scan_type")
        scan_counts = {row["scan_type"]: row["total"] for row in cursor.fetchall()}

        cursor.execute("SELECT risk_level, COUNT(*) AS total FROM scan_history GROUP BY risk_level")
        risk_counts = {row["risk_level"]: row["total"] for row in cursor.fetchall()}

        cursor.execute("""
            SELECT id, scan_type, risk_level, created_at
            FROM scan_history ORDER BY id DESC LIMIT 1
        """)
        latest_record = cursor.fetchone()
        latest_scan = None
        if latest_record:
            latest_scan = {
                "scan_id": latest_record["id"],
                "scan_type": latest_record["scan_type"],
                "risk_level": latest_record["risk_level"],
                "created_at": latest_record["created_at"]
            }

        return jsonify({
            "status": "success",
            "total_scans": total_scans,
            "scanner_stats": {
                "message": scan_counts.get("Message", 0),
                "website": scan_counts.get("Website", 0),
                "qr_code": scan_counts.get("QR Code", 0),
                "phone": scan_counts.get("Phone", 0)
            },
            "risk_stats": {
                "high": risk_counts.get("High", 0),
                "medium": risk_counts.get("Medium", 0),
                "low": risk_counts.get("Low", 0),
                "no_obvious_indicators": risk_counts.get("No obvious indicators", 0),
                "not_assessed": risk_counts.get("Not assessed", 0)
            },
            "latest_scan": latest_scan
        }), 200
    except Exception:
        app.logger.exception("Dashboard statistics error")
        return jsonify({"status": "error", "message": "Unable to retrieve dashboard statistics."}), 500
    finally:
        if connection:
            connection.close()


# ==========================================
# SECURITY ALERTS
# ==========================================

@app.route("/api/alerts", methods=["GET"])
def get_security_alerts():
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, alert_type, message, risk_level, created_at
            FROM security_alerts ORDER BY id DESC LIMIT 50
        """)
        records = cursor.fetchall()
        alerts = [
            {
                "alert_id": record["id"],
                "alert_type": record["alert_type"],
                "message": record["message"],
                "risk_level": record["risk_level"],
                "created_at": record["created_at"]
            }
            for record in records
        ]
        return jsonify({
            "status": "success",
            "total_alerts": len(alerts),
            "alerts": alerts
        }), 200
    except Exception:
        app.logger.exception("Security alerts error")
        return jsonify({"status": "error", "message": "Unable to retrieve security alerts."}), 500
    finally:
        if connection:
            connection.close()


# ==========================================
# HARDWARE STATUS (GET)
# ==========================================

@app.route("/api/hardware/status", methods=["GET"])
def get_hardware_status():
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT device_name, connection_status, last_seen, led_status, buzzer_status
            FROM device_status ORDER BY id DESC LIMIT 1
        """)
        device = cursor.fetchone()
        device_data = dict(device) if device else {
            "device_name": "ESP32 Devkit v1",
            "connection_status": "Offline",
            "last_seen": None,
            "led_status": "OFF",
            "buzzer_status": "OFF"
        }

        cursor.execute("""
            SELECT alert_type, message, risk_level, phone_number, created_at
            FROM security_alerts ORDER BY id DESC LIMIT 1
        """)
        latest_alert = cursor.fetchone()

        alert_data = None
        if latest_alert:
            alert_data = dict(latest_alert)

        return jsonify({
            "status": "success",
            "device": device_data,
            "latest_alert": alert_data
        }), 200
    except Exception:
        app.logger.exception("Hardware status error")
        return jsonify({"status": "error", "message": "Unable to retrieve hardware status."}), 500
    finally:
        if connection:
            connection.close()


# ==========================================
# HARDWARE STATUS (POST)
# ==========================================

@app.route("/api/hardware/status", methods=["POST"])
def update_hardware_status():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"status": "error", "message": "Please send valid JSON data."}), 400

    device_name = data.get("device_name", "ESP32")
    connection_status = data.get("connection_status")
    led_status = data.get("led_status")
    buzzer_status = data.get("buzzer_status")

    if not isinstance(device_name, str) or not device_name.strip():
        return jsonify({"status": "error", "message": "Invalid device name."}), 400
    if connection_status not in ["Online", "Offline"]:
        return jsonify({"status": "error", "message": "Invalid connection status."}), 400
    if led_status not in ["ON", "OFF"]:
        return jsonify({"status": "error", "message": "Invalid LED status."}), 400
    if buzzer_status not in ["ON", "OFF"]:
        return jsonify({"status": "error", "message": "Invalid buzzer status."}), 400

    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT id FROM device_status ORDER BY id DESC LIMIT 1")
        existing = cursor.fetchone()

        if existing:
            cursor.execute("""
                UPDATE device_status
                SET device_name = ?, connection_status = ?,
                    last_seen = CURRENT_TIMESTAMP,
                    led_status = ?, buzzer_status = ?
                WHERE id = ?
            """, (device_name.strip(), connection_status, led_status, buzzer_status, existing["id"]))
        else:
            cursor.execute("""
                INSERT INTO device_status
                (device_name, connection_status, last_seen, led_status, buzzer_status)
                VALUES (?, ?, CURRENT_TIMESTAMP, ?, ?)
            """, (device_name.strip(), connection_status, led_status, buzzer_status))

        connection.commit()
        return jsonify({"status": "success", "message": "Hardware status updated successfully."}), 200
    except Exception:
        app.logger.exception("Hardware update error")
        return jsonify({"status": "error", "message": "Unable to update hardware status."}), 500
    finally:
        if connection:
            connection.close()


# ==========================================
# RUN
# ==========================================

if __name__ == "__main__":
    start_mdns()          
    from serial_bridge import start_bridge     # <-- ADD
    start_bridge()                        
    app.run(host="0.0.0.0", port=5000, debug=True)