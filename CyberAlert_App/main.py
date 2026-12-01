import json
import os
import random
import threading
import webbrowser
from datetime import datetime

import requests
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.factory import Factory
from kivy.graphics import Color, Ellipse, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import (BooleanProperty, ColorProperty, NumericProperty,
                             StringProperty)
from kivy.utils import platform
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.screen import MDScreen
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText

import qr_reader
import shared
from btlink import BluetoothLink

# Flask must run with app.run(host="0.0.0.0", port=5000)
# Server address is now editable in Protection Settings (default: shared.DEFAULT_BACKEND)

COLOR_WHITE = (1, 1, 1, 1)
COLOR_RED = (1, 0.39, 0.47, 1)
COLOR_ORANGE = (1, 0.7, 0.3, 1)
COLOR_GREEN = (0.21, 0.85, 0.60, 1)
COLOR_CYAN = (0.22, 0.84, 1, 1)
COLOR_WARN = (1, 0.5, 0, 1)

LEVEL_COLORS = {
    "high": COLOR_RED, "alert": COLOR_RED,
    "medium": COLOR_ORANGE,
    "low": COLOR_GREEN,
    "info": COLOR_CYAN,
}
SOURCE_ICONS = {
    "message": "message-text", "website": "web", "qr": "qrcode",
    "phone": "phone", "esp32": "chip",
}


def make(class_name, **props):
    """Create a kv dynamic-class widget. Its properties exist only after __init__,
    so they must be set afterwards (passing them as kwargs raises TypeError)."""
    widget = getattr(Factory, class_name)()
    for key, value in props.items():
        setattr(widget, key, value)
    return widget


TIPS = [
    "Never share OTP or PIN codes, even with someone who claims to be from your bank.",
    "Check the full web address before logging in. Fake sites copy real names.",
    "Urgent messages with threats or prizes are a classic scam sign.",
    "Scan unknown QR codes first. A QR can hide a harmful link.",
    "Unknown number asking for money or codes? Hang up and call back officially.",
]


class RootLayout(MDBoxLayout):
    pass


class OrbBackground(MDBoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(0.25, 0.36, 0.74, 0.15)
            self.orb1 = Ellipse(size=(400, 400))
            Color(0.47, 0.25, 0.74, 0.12)
            self.orb2 = Ellipse(size=(350, 350))
        self.bind(pos=self.update_orbs, size=self.update_orbs)
        self.update_orbs()

    def update_orbs(self, *args):
        self.orb1.pos = (self.x - 100, self.y + 200)
        self.orb2.pos = (self.x + 250, self.y - 100)


class GlassCard(MDCard):
    """Look is defined in the <GlassCard> rule in cyberalert.kv"""


class DeveloperCard(GlassCard):
    """Layout is defined in the <DeveloperCard> rule in cyberalert.kv"""


class LoaderScreen(MDScreen):
    def on_enter(self, *args):
        # on_enter fires while the kv file is still loading (ids not ready yet),
        # so wait one frame before touching self.ids
        Clock.schedule_once(self._start_pulse, 0)
        Clock.schedule_once(self.switch_to_dashboard, 2.5)

    def _start_pulse(self, dt):
        icon = self.ids.get("loader_icon")
        if icon is None:
            return
        pulse = Animation(opacity=0.35, d=0.9) + Animation(opacity=1, d=0.9)
        pulse.repeat = True
        pulse.start(icon)

    def switch_to_dashboard(self, dt):
        icon = self.ids.get("loader_icon")
        if icon is not None:
            Animation.cancel_all(icon)
        self.manager.current = "dashboard"


# ====================================================================
# DASHBOARD
# ====================================================================
class DashboardScreen(MDScreen):
    def on_enter(self, *args):
        self.ids.tip_label.text = random.choice(TIPS)
        self.load_recent()
        self.reload()

    def reload(self):
        self.ids.system_status.text = "Connecting..."
        threading.Thread(target=self.fetch_stats, daemon=True).start()

    def fetch_stats(self):
        try:
            res = requests.get(f"{shared.backend_url()}/api/dashboard/stats", timeout=5)
            res.raise_for_status()
            data = res.json()
            Clock.schedule_once(lambda dt: self.update_ui(data))
        except Exception:
            Clock.schedule_once(lambda dt: self.set_offline())

    def update_ui(self, data):
        self.ids.total_scans.text = str(data.get("total_scans", 0))
        self.ids.high_risk.text = str(data.get("risk_stats", {}).get("high", 0))
        self.ids.system_status.text = "System Ready"
        self.ids.system_status.text_color = COLOR_GREEN
        self.ids.hero_icon.icon = "shield-check"
        self.ids.hero_icon.text_color = COLOR_GREEN

    def set_offline(self):
        app = MDApp.get_running_app()
        scans = [h for h in app.get_history() if h["source"] != "esp32"]
        high = [h for h in scans if h["level"] == "high"]
        self.ids.total_scans.text = str(len(scans))
        self.ids.high_risk.text = str(len(high))
        self.ids.system_status.text = "Server Offline"
        self.ids.system_status.text_color = COLOR_RED
        self.ids.hero_icon.icon = "shield-alert"
        self.ids.hero_icon.text_color = COLOR_RED

    def load_recent(self):
        box = self.ids.recent_box
        box.clear_widgets()
        items = MDApp.get_running_app().get_history(5)
        if not items:
            box.add_widget(Factory.TextLabel(
                text="No activity yet. Run a scan to see it here.",
                size_hint_y=None, height=dp(30),
                text_color=(0.6, 0.6, 0.6, 1)))
            return
        for h in items:
            box.add_widget(make(
                "RecentItem",
                icon=SOURCE_ICONS.get(h["source"], "shield"),
                title=h["result"],
                subtitle=f'{h["source"].title()} - {h["time"]} - {h["text"][:34]}',
                accent=LEVEL_COLORS.get(h["level"], COLOR_CYAN),
            ))


# ====================================================================
# SCANNERS
# ====================================================================
class ScanScreen(MDScreen):
    """One base class for all 4 scanners (text/layout comes from kv)."""
    title = StringProperty("")
    description = StringProperty("")
    hint = StringProperty("")
    button_text = StringProperty("SCAN")
    accent = ColorProperty(COLOR_GREEN)
    multiline = BooleanProperty(False)

    endpoint = ""
    payload_key = ""
    history_source = ""
    empty_message = "Please enter something."
    _last_value = ""

    RISK_LEVELS = {"High": "high", "Medium": "medium", "Low": "low"}
    show_qr_tools = False

    def on_kv_post(self, base_widget):
        if not self.show_qr_tools:
            row = self.ids.qr_tools
            row.parent.remove_widget(row)

    def show(self, text, color):
        self.ids.result_card.opacity = 1
        self.ids.result_label.text = text
        self.ids.result_label.text_color = color
        self.ids.result_card.line_color = color

    def paste(self):
        self.ids.input_field.text = Clipboard.paste() or ""

    def scan(self):
        value = self.ids.input_field.text.strip()
        if not value:
            self.show(self.empty_message, COLOR_WARN)
            return
        self._last_value = value
        self.show("Analyzing...", COLOR_WHITE)
        threading.Thread(target=self._post, args=(value,), daemon=True).start()

    def _post(self, value):
        try:
            res = requests.post(f"{shared.backend_url()}{self.endpoint}",
                                json={self.payload_key: value}, timeout=8)
            data = res.json()
        except Exception:
            Clock.schedule_once(lambda dt: self.show("Network Error.", COLOR_RED))
            return
        Clock.schedule_once(lambda dt: self.handle_result(data))

    def save(self, result, level):
        MDApp.get_running_app().add_history(
            self.history_source, self._last_value, result, level)

    def handle_result(self, data):
        if data.get("status") == "success":
            risk = data.get("risk_level", "Unknown")
            level = self.RISK_LEVELS.get(risk, "info")
            self.show(f"Risk Level: {risk}", LEVEL_COLORS.get(level, COLOR_WHITE))
            self.save(f"Risk: {risk}", level)
        else:
            self.show(data.get("message", "Error"), COLOR_RED)


class MessageScreen(ScanScreen):
    endpoint = "/api/scan/message"
    payload_key = "message"
    history_source = "message"
    empty_message = "Please enter a message."


class WebsiteScreen(ScanScreen):
    endpoint = "/api/scan/website"
    payload_key = "url"
    history_source = "website"
    empty_message = "Please enter a URL."


class QRScreen(ScanScreen):
    endpoint = "/api/scan/qr"
    payload_key = "content"
    history_source = "qr"
    empty_message = "Please enter QR content."
    show_qr_tools = True

    def scan_camera(self):
        self.show("Opening camera...", COLOR_WHITE)
        qr_reader.scan_camera(self._qr_found, self._qr_error)

    def scan_photo(self):
        self.show("Choose a photo...", COLOR_WHITE)
        qr_reader.scan_photo(self._qr_found, self._qr_error)

    def _qr_found(self, text):
        self.ids.input_field.text = text
        self.scan()                       # send to backend automatically

    def _qr_error(self, message):
        self.show(message, COLOR_WARN)


class PhoneScreen(ScanScreen):
    endpoint = "/api/scan/phone"
    payload_key = "phone"
    history_source = "phone"
    empty_message = "Please enter a phone number."

    def handle_result(self, data):
        if data.get("status") == "success":
            country = data.get("country", "Unknown")
            network = data.get("network", "Unknown")
            self.show(f"Country: {country}\nNetwork: {network}", COLOR_GREEN)
            self.save(f"{country} - {network}", "info")
        else:
            self.show(data.get("message", "Invalid Number"), COLOR_RED)


# ====================================================================
# ESP32 DEVICE (Bluetooth)
# ====================================================================
class DeviceScreen(MDScreen):
    def on_enter(self, *args):
        self.refresh_devices()

    def refresh_devices(self):
        app = MDApp.get_running_app()
        box = self.ids.device_box
        box.clear_widgets()
        devices = app.bt.paired_devices()
        if not devices:
            box.add_widget(Factory.TextLabel(
                text="No paired devices. Turn on Bluetooth and pair the ESP32 first.",
                size_hint_y=None, height=dp(40),
                text_color=(0.6, 0.6, 0.6, 1)))
            return
        for name, address in devices:
            box.add_widget(make("DeviceItem", dev_name=name, dev_address=address))

    def send_command(self):
        text = self.ids.cmd_input.text.strip()
        if text:
            MDApp.get_running_app().send_text(text)
            self.ids.cmd_input.text = ""


class SettingsScreen(MDScreen):
    """Switches for auto SMS scan / call alert (layout is in cyberalert.kv)."""

    def on_enter(self, *args):
        MDApp.get_running_app().load_settings_into(self)


class DeveloperScreen(MDScreen):
    pass


# ====================================================================
# APP
# ====================================================================
class CyberAlertApp(MDApp):
    dev_image = StringProperty("")
    bt_status_text = StringProperty("Not connected")
    bt_connected = BooleanProperty(False)
    alert_count = NumericProperty(0)
    log_text = StringProperty("No data yet...")
    protection_text = StringProperty("Tap to set up auto protection")

    def build(self):
        self.theme_cls.theme_style = "Dark"
        if platform in ("win", "linux", "macosx"):
            Window.size = (400, 780)          # phone-like window for testing

        base = os.path.dirname(os.path.abspath(__file__))
        for icon_name in ("icon.png", "cyberalert.ico"):
            p = os.path.join(base, icon_name)
            if os.path.exists(p):
                self.icon = p
                break

        candidates = [
            "developer.jpg", "developer.jpeg", "developer.png",
            "Bheesham Shastri.jpeg", "Bheesham Shastri.jpg",
            os.path.join("..", "frontend", "assets", "images", "Bheesham Shastri.jpeg"),
            os.path.join("assets", "Bheesham Shastri.jpeg"),
        ]
        for name in candidates:
            path = os.path.normpath(os.path.join(base, name))
            if os.path.exists(path):
                self.dev_image = path
                break

        if platform != "android":
            shared.set_data_dir(self.user_data_dir)
        self._loading = False
        self._log = []
        self.bt = BluetoothLink(self._on_bt_line, self._on_bt_state)
        return self.root      # root comes from cyberalert.kv

    def on_start(self):
        self.alert_count = len([h for h in self.get_history() if h["level"] == "alert"])
        if platform == "android":
            try:
                from android.permissions import request_permissions
                request_permissions([
                    "android.permission.BLUETOOTH_CONNECT",
                    "android.permission.BLUETOOTH_SCAN",
                    "android.permission.ACCESS_FINE_LOCATION",
                ])
            except Exception:
                pass
        self.sync_service()

    # ---------- navigation / helpers
    def go(self, screen_name):
        self.root.ids.screen_manager.current = screen_name
        self.root.ids.nav_drawer.set_state("close")

    def toggle_drawer(self):
        self.root.ids.nav_drawer.set_state("toggle")

    def snack(self, text):
        try:
            MDSnackbar(MDSnackbarText(text=text), y=dp(24),
                       pos_hint={"center_x": 0.5}, size_hint_x=0.9).open()
        except Exception as e:
            # Old GPU / driver (e.g. Intel HD 4400) cannot create the FBO that
            # MDSnackbar needs -> fall back to a plain Kivy toast (no FBO).
            print("MDSnackbar failed, using simple toast:", e)
            self._simple_toast(text)

    def _simple_toast(self, text):
        from kivy.uix.label import Label
        old = getattr(self, "_toast", None)
        if old is not None and old.parent is not None:
            Window.remove_widget(old)
        width = Window.width * 0.9
        lbl = Label(text=text, size_hint=(None, None), color=(1, 1, 1, 1),
                    halign="center", valign="middle")
        lbl.text_size = (width - dp(24), None)
        lbl.texture_update()
        lbl.size = (width, lbl.texture_size[1] + dp(24))
        lbl.pos = ((Window.width - width) / 2, dp(24))
        with lbl.canvas.before:
            Color(0.15, 0.16, 0.22, 0.96)
            RoundedRectangle(pos=lbl.pos, size=lbl.size, radius=[dp(12)])
        Window.add_widget(lbl)
        self._toast = lbl
        Clock.schedule_once(
            lambda dt: Window.remove_widget(lbl) if lbl.parent is not None else None, 2.5)

    def open_url(self, url):
        if platform == "android":
            try:
                from jnius import autoclass
                Intent = autoclass("android.content.Intent")
                Uri = autoclass("android.net.Uri")
                activity = autoclass("org.kivy.android.PythonActivity").mActivity
                activity.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
            except Exception as e:
                self.snack(f"Cannot open link: {e}")
        else:
            webbrowser.open(url)

    def refresh(self):
        """Reload button: dashboard stats + recent activity + device list."""
        sm = self.root.ids.screen_manager
        dash = sm.get_screen("dashboard")
        dash.load_recent()
        dash.reload()
        sm.get_screen("device").refresh_devices()
        self.snack("Refreshed")

    # ---------- history (saved on the phone as JSON, shared with the background service)
    def get_history(self, limit=None):
        return shared.load_history(limit)

    def add_history(self, source, text, result, level="info"):
        shared.add_history(source, text, result, level)

    # ---------- auto protection (SMS scan / call alert)
    PERMS = {
        "sms_scan": ["android.permission.RECEIVE_SMS"],
        "call_alert": ["android.permission.READ_PHONE_STATE",
                       "android.permission.READ_CALL_LOG",
                       "android.permission.READ_CONTACTS"],
    }
    NOTIFY_PERM = "android.permission.POST_NOTIFICATIONS"

    def load_settings_into(self, screen):
        settings = shared.load_settings()
        self._loading = True
        try:
            screen.ids.row_sms.ids.sw.active = bool(settings["sms_scan"])
            screen.ids.row_call.ids.sw.active = bool(settings["call_alert"])
            screen.ids.row_safe.ids.sw.active = bool(settings["notify_safe"])
            screen.ids.backend_field.text = settings["backend_url"]
        finally:
            self._loading = False
        self.update_protection_text()

    def on_setting_toggle(self, key, value):
        if self._loading:
            return
        shared.update_setting(key, bool(value))
        if value and key in self.PERMS:
            self.ask_permissions(self.PERMS[key] + [self.NOTIFY_PERM])
        self.sync_service()

    def update_protection_text(self):
        s = shared.load_settings()
        parts = [name for key, name in (("sms_scan", "SMS"), ("call_alert", "Calls")) if s[key]]
        self.protection_text = ("Auto protection ON: " + " + ".join(parts)) if parts \
            else "Auto protection OFF - tap to set up"

    def ask_permissions(self, perms):
        if platform != "android":
            self.snack("Permissions are asked on the Android phone")
            return
        try:
            from android.permissions import request_permissions

            def done(permissions, grants):
                Clock.schedule_once(lambda dt: self._after_permissions(grants))
            request_permissions(perms, done)
        except Exception as e:
            self.snack(f"Permission error: {e}")

    def _after_permissions(self, grants):
        self.sync_service(restart=True)
        self.snack("Permissions allowed" if grants and all(grants)
                   else "Some permissions denied - protection may not work fully")

    def allow_all_permissions(self):
        perms = [self.NOTIFY_PERM] + self.PERMS["sms_scan"] + self.PERMS["call_alert"]
        self.ask_permissions(perms)

    def ask_camera(self):
        self.ask_permissions(["android.permission.CAMERA"])

    def sync_service(self, restart=False):
        """Start the background service when a switch is ON, stop it when both are OFF."""
        self.update_protection_text()
        if platform != "android":
            return
        s = shared.load_settings()
        want = s["sms_scan"] or s["call_alert"]
        try:
            from jnius import autoclass
            service = autoclass("org.cyber.cyberalert.ServiceGuard")
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            if not want:
                service.stop(activity)
                return
            if restart:
                service.stop(activity)
            try:
                service.start(activity, "icon", "CyberAlert", "Protection is ON", "")
            except Exception:
                service.start(activity, "")
        except Exception as e:
            self.snack(f"Protection service error: {e}")

    def open_battery_settings(self):
        if platform != "android":
            self.snack("Battery settings open only on Android")
            return
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Settings = autoclass("android.provider.Settings")
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            activity.startActivity(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS))
        except Exception as e:
            self.snack(f"Cannot open settings: {e}")

    def save_backend(self, text):
        url = (text or "").strip().rstrip("/")
        if not url:
            url = shared.DEFAULT_BACKEND
        if not url.startswith(("http://", "https://")):
            url = "http://" + url
        shared.update_setting("backend_url", url)
        self.snack(f"Server saved: {url}")

    # ---------- Bluetooth
    def connect_device(self, address, name=""):
        self.bt.connect(address, name)

    def disconnect_device(self):
        self.bt.disconnect()

    def open_bt_settings(self):
        if not self.bt.open_settings():
            self.snack("Bluetooth settings open only on Android")

    def send_text(self, text):
        if not self.bt.connected:
            self.snack("Not connected to ESP32")
            return
        if self.bt.send(text):
            self._log_add(f"> {text}")

    def _log_add(self, line):
        stamp = datetime.now().strftime("%H:%M:%S")
        self._log.append(f"{stamp}  {line}")
        self._log = self._log[-40:]
        self.log_text = "\n".join(reversed(self._log))     # newest first

    def _on_bt_state(self, kind, text):
        def apply(dt):
            self.bt_connected = (kind == "connected")
            self.bt_status_text = text
            self._log_add(f"[{kind}] {text}")
            self.snack(text)
        Clock.schedule_once(apply)

    def _on_bt_line(self, line):
        Clock.schedule_once(lambda dt: self._handle_line(line))

    def _handle_line(self, line):
        line = line.strip()
        if not line:
            return
        self._log_add(f"< {line}")
        text, is_alert = line, False
        try:
            data = json.loads(line)
            if isinstance(data, dict):
                text = str(data.get("msg") or json.dumps(data))
                is_alert = data.get("type") == "alert"
        except ValueError:
            if line.upper().startswith("ALERT"):
                is_alert = True
                text = line.split(":", 1)[-1].strip() or line
        self.add_history("esp32", text, "ESP32 Alert" if is_alert else "ESP32 Data",
                         "alert" if is_alert else "info")
        if is_alert:
            self.alert_count += 1
            self.snack(f"ALERT: {text}")
        self.root.ids.screen_manager.get_screen("dashboard").load_recent()


if __name__ == "__main__":
    CyberAlertApp().run()