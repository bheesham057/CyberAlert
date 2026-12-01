"""Classic Bluetooth (SPP / RFCOMM) link to an ESP32 running BluetoothSerial.

* On Android it uses pyjnius + android.bluetooth.
* On PC (Windows/Linux/Mac) it runs a DEMO mode so you can test the UI.

Protocol: the ESP32 sends one message per line (ends with \n).
  JSON  : {"type":"alert","msg":"Suspicious device"}   or {"type":"data","msg":"..."}
  Plain : ALERT:something   or any text
"""
import threading
import time

from kivy.utils import platform

SPP_UUID = "00001101-0000-1000-8000-00805F9B34FB"


class BluetoothLink:
    def __init__(self, on_line, on_state):
        self.on_line = on_line      # on_line(str)           (called from a thread)
        self.on_state = on_state    # on_state(kind, text)   (called from a thread)
        self.connected = False
        self.demo = platform != "android"
        self._stop = threading.Event()
        self._socket = None
        self._out = None

    # ---------------------------------------------------------- helpers
    def _adapter(self):
        from jnius import autoclass
        return autoclass("android.bluetooth.BluetoothAdapter").getDefaultAdapter()

    def paired_devices(self):
        """Returns [(name, address), ...] of devices already paired in Android settings."""
        if self.demo:
            return [("CyberAlert-ESP32 (demo)", "00:00:00:00:00:00")]
        try:
            adapter = self._adapter()
            if adapter is None:
                self.on_state("error", "This phone has no Bluetooth")
                return []
            if not adapter.isEnabled():
                self.on_state("error", "Bluetooth is OFF - turn it on")
                return []
            return [(d.getName(), d.getAddress()) for d in adapter.getBondedDevices().toArray()]
        except Exception as e:
            self.on_state("error", f"Bluetooth error: {e}")
            return []

    def open_settings(self):
        if self.demo:
            return False
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Settings = autoclass("android.provider.Settings")
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            activity.startActivity(Intent(Settings.ACTION_BLUETOOTH_SETTINGS))
            return True
        except Exception as e:
            self.on_state("error", f"Cannot open settings: {e}")
            return False

    # ---------------------------------------------------------- connect
    def connect(self, address, name=""):
        if self.connected:
            self.disconnect()
        self._stop.clear()
        threading.Thread(target=self._run, args=(address, name), daemon=True).start()

    def _run(self, address, name):
        label = name or address
        self.on_state("connecting", f"Connecting to {label}...")
        if self.demo:
            time.sleep(1)
            self.connected = True
            self.on_state("connected", f"Connected to {label}")
            self._demo_loop()
            return
        try:
            from jnius import autoclass
            UUID = autoclass("java.util.UUID")
            BufferedReader = autoclass("java.io.BufferedReader")
            InputStreamReader = autoclass("java.io.InputStreamReader")
            adapter = self._adapter()
            device = adapter.getRemoteDevice(address)
            adapter.cancelDiscovery()
            sock = device.createRfcommSocketToServiceRecord(UUID.fromString(SPP_UUID))
            sock.connect()
            self._socket = sock
            self._out = sock.getOutputStream()
            reader = BufferedReader(InputStreamReader(sock.getInputStream()))
            self.connected = True
            self.on_state("connected", f"Connected to {label}")
            while not self._stop.is_set():
                line = reader.readLine()      # blocks until a full line arrives
                if line is None:
                    break
                self.on_line(str(line))
        except Exception as e:
            if not self._stop.is_set():
                self.on_state("error", f"Connection failed: {e}")
        finally:
            was_connected = self.connected
            self._close()
            if was_connected and not self._stop.is_set():
                self.on_state("disconnected", "Connection lost")

    def _demo_loop(self):
        n = 0
        while not self._stop.is_set():
            time.sleep(4)
            if self._stop.is_set():
                break
            n += 1
            if n % 3 == 0:
                self.on_line('{"type":"alert","msg":"Suspicious activity detected (demo)"}')
            else:
                self.on_line('{"type":"data","msg":"heartbeat %d"}' % n)
        self.connected = False

    # ---------------------------------------------------------- send / close
    def send(self, text):
        if not self.connected:
            return False
        if self.demo:
            self.on_line('{"type":"data","msg":"echo: %s"}' % text.replace('"', "'"))
            return True
        try:
            self._out.write(bytearray((text + "\n").encode("utf-8")))
            self._out.flush()
            return True
        except Exception as e:
            self.on_state("error", f"Send failed: {e}")
            return False

    def _close(self):
        self.connected = False
        try:
            if self._socket is not None:
                self._socket.close()
        except Exception:
            pass
        self._socket = None
        self._out = None

    def disconnect(self):
        was = self.connected
        self._stop.set()
        self._close()
        if was:
            self.on_state("disconnected", "Not connected")