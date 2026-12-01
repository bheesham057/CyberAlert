"""
CyberAlert USB Serial test sender
---------------------------------
Install:
    py -m pip install pyserial

Run (replace COM9 with the ESP32 port shown in Arduino IDE):
    py usb_test.py COM9

Close Arduino IDE Serial Monitor before running this script.
"""

import json
import sys
import time

try:
    import serial
except ImportError:
    print("pyserial is missing. Install it with: py -m pip install pyserial")
    raise SystemExit(1)


def main():
    port = sys.argv[1] if len(sys.argv) > 1 else "COM9"
    baud = 115200

    print(f"Connecting to ESP32 on {port} at {baud} baud...")
    try:
        with serial.Serial(port, baud, timeout=1) as esp:
            time.sleep(2)  # ESP32 may reset when the serial port opens.
            esp.reset_input_buffer()

            print("Connected. Sending PING...")
            esp.write((json.dumps({"type": "PING"}) + "\n").encode("utf-8"))

            deadline = time.time() + 4
            while time.time() < deadline:
                line = esp.readline().decode("utf-8", errors="replace").strip()
                if line:
                    print("ESP32:", line)
                    try:
                        if json.loads(line).get("type") == "PONG":
                            break
                    except json.JSONDecodeError:
                        pass

            print("\nChoose a test result:")
            print("1 = High risk (red LED + buzzer)")
            print("2 = Medium risk (blue LED)")
            print("3 = Low risk (green LED)")
            choice = input("Enter 1, 2, or 3: ").strip()

            risk_by_choice = {"1": "High", "2": "Medium", "3": "Low"}
            if choice not in risk_by_choice:
                print("No valid test selected.")
                return

            message = input("Enter a short alert message: ").strip()
            if not message:
                message = "USB test alert"

            payload = {
                "type": "ALERT",
                "risk": risk_by_choice[choice],
                "message": message,
            }
            esp.write((json.dumps(payload) + "\n").encode("utf-8"))
            print("\nSent:", json.dumps(payload))

            print("\nESP32 responses (Ctrl+C to stop):")
            try:
                while True:
                    line = esp.readline().decode("utf-8", errors="replace").strip()
                    if line:
                        print("ESP32:", line)
            except KeyboardInterrupt:
                print("\nUSB test stopped.")

    except serial.SerialException as exc:
        print(f"Could not open {port}: {exc}")
        print("Check the COM port and close Arduino IDE Serial Monitor.")


if __name__ == "__main__":
    main()
