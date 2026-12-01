"""CyberAlert background protection (Android foreground service).

* Incoming SMS  -> scanned automatically -> notification in the status bar
* Incoming call -> number checked        -> warning notification in the status bar

Settings are read from settings.json on every event, so the switches in the app
work immediately. This file only runs on Android (started by the app).
"""
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import shared  # noqa: E402
from jnius import PythonJavaClass, autoclass, cast, java_method  # noqa: E402

PythonService = autoclass("org.kivy.android.PythonService")
ctx = PythonService.mService
SDK = autoclass("android.os.Build$VERSION").SDK_INT
CHANNEL = "cyberalert_warnings"


def log(*args):
    print("[CyberAlert service]", *args, flush=True)


def has_permission(name):
    try:
        return ctx.checkSelfPermission(name) == 0      # 0 == PERMISSION_GRANTED
    except Exception:
        return False


# ====================================================================== notifications
class Notifier:
    def __init__(self):
        self.nm = cast("android.app.NotificationManager",
                       ctx.getSystemService("notification"))
        if SDK >= 26:
            Channel = autoclass("android.app.NotificationChannel")
            Manager = autoclass("android.app.NotificationManager")
            channel = Channel(CHANNEL, "CyberAlert warnings", Manager.IMPORTANCE_HIGH)
            channel.setDescription("Scam SMS and suspicious call warnings")
            self.nm.createNotificationChannel(channel)

    def show(self, nid, title, text):
        """Showing again with the same nid updates that notification."""
        try:
            Builder = autoclass("android.app.Notification$Builder")
            BigText = autoclass("android.app.Notification$BigTextStyle")
            PendingIntent = autoclass("android.app.PendingIntent")
            builder = Builder(ctx, CHANNEL) if SDK >= 26 else Builder(ctx)
            builder.setSmallIcon(ctx.getApplicationInfo().icon)
            builder.setContentTitle(title)
            builder.setContentText(text)
            builder.setStyle(BigText().bigText(text))
            builder.setAutoCancel(True)
            builder.setPriority(1)                      # PRIORITY_HIGH (pop-up on old Android)
            if SDK < 26:
                builder.setDefaults(-1)                 # sound + vibrate
            launch = ctx.getPackageManager().getLaunchIntentForPackage(ctx.getPackageName())
            flags = PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
            builder.setContentIntent(PendingIntent.getActivity(ctx, 0, launch, flags))
            self.nm.notify(int(nid), builder.build())
        except Exception as e:
            log("notification failed:", e)


notifier = None


# ====================================================================== receivers
class _Callback(PythonJavaClass):
    __javainterfaces__ = ["org/kivy/android/GenericBroadcastReceiverCallback"]
    __javacontext__ = "app"

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    @java_method("(Landroid/content/Context;Landroid/content/Intent;)V")
    def onReceive(self, context, intent):
        try:
            self.fn(context, intent)
        except Exception as e:
            log("receiver error:", e)


_keep = []      # keep Java listeners alive (avoid garbage collection)


def register(actions, fn):
    try:
        Receiver = autoclass("org.kivy.android.GenericBroadcastReceiver")
        IntentFilter = autoclass("android.content.IntentFilter")
        callback = _Callback(fn)
        receiver = Receiver(callback)
        flt = IntentFilter()
        for action in actions:
            flt.addAction(action)
        ctx.registerReceiver(receiver, flt)
        _keep.append((callback, receiver))
        return True
    except Exception as e:
        log("direct register failed, trying android.broadcast:", e)
    try:
        from android.broadcast import BroadcastReceiver
        br = BroadcastReceiver(fn, actions=list(actions))
        br.start()
        _keep.append(br)
        return True
    except Exception as e:
        log("register failed:", e)
        return False


# ====================================================================== SMS
_sms_id = [1000]


def on_sms(context, intent):
    if not shared.load_settings().get("sms_scan"):
        return
    Intents = autoclass("android.provider.Telephony$Sms$Intents")
    messages = Intents.getMessagesFromIntent(intent)
    if not messages:
        return
    sender = str(messages[0].getOriginatingAddress() or "Unknown")
    body = "".join(str(m.getMessageBody() or "") for m in messages)
    threading.Thread(target=handle_sms, args=(sender, body), daemon=True).start()


def handle_sms(sender, body):
    settings = shared.load_settings()
    level, how = shared.scan_message(body)
    note = " (offline check)" if how == "offline" else ""
    shared.add_history("message", f"{sender}: {body[:60]}",
                       f"SMS risk: {level.title()}{note}", level)
    if level == "low" and not settings.get("notify_safe"):
        return
    _sms_id[0] = 1000 + (_sms_id[0] - 999) % 500
    if level == "high":
        title = f"HIGH RISK SMS from {sender}"
        text = "Looks like a scam. Do not click links or share OTP/PIN. " + body[:120]
    elif level == "medium":
        title = f"Suspicious SMS from {sender}"
        text = "Be careful before you reply or click. " + body[:120]
    else:
        title = f"SMS from {sender} looks safe"
        text = body[:120]
    notifier.show(_sms_id[0], title + note, text)


# ====================================================================== calls
_call = {"ring": 0, "handled": False, "pending": False, "number": "", "warned": False}
_lock = threading.Lock()


def is_contact(number):
    """True / False, or None when the contacts permission is missing."""
    if not has_permission("android.permission.READ_CONTACTS"):
        return None
    try:
        Uri = autoclass("android.net.Uri")
        Lookup = autoclass("android.provider.ContactsContract$PhoneLookup")
        uri = Uri.withAppendedPath(Lookup.CONTENT_FILTER_URI, Uri.encode(number))
        cursor = ctx.getContentResolver().query(uri, None, None, None, None)
        if cursor is None:
            return False
        try:
            return cursor.getCount() > 0
        finally:
            cursor.close()
    except Exception as e:
        log("contact lookup failed:", e)
        return None


def handle_call(raw, ring):
    settings = shared.load_settings()
    number = shared.normalize_number(raw)
    known = is_contact(number) if number else None
    level, reason = shared.classify_call(number, known, settings.get("blocklist", []))
    label = number or "Hidden number"
    shared.add_history("phone", label, reason, level)
    if level == "low":
        return
    nid = 2000 + ring % 100
    title = ("HIGH RISK CALL: " if level == "high" else "Unknown call: ") + label
    advice = " Never share OTP, PIN or bank details on a call."
    notifier.show(nid, title, reason + "." + advice)
    if number:
        info = shared.scan_phone_online(number)
        if info:
            notifier.show(nid, title, f"{reason} ({info})." + advice)


def _wait_for_number(ring):
    time.sleep(2)           # Android sometimes sends the number in a second broadcast
    with _lock:
        if _call["handled"] or _call["ring"] != ring:
            return
        _call["handled"] = True
    if has_permission("android.permission.READ_CALL_LOG"):
        handle_call("", ring)
    elif not _call["warned"]:
        _call["warned"] = True
        notifier.show(1999, "CyberAlert: caller number not available",
                      "Open CyberAlert > Protection Settings > Allow permissions "
                      "(Call log) to check who is calling.")


def on_phone_state(context, intent):
    if not shared.load_settings().get("call_alert"):
        return
    state = intent.getStringExtra("state")
    number = intent.getStringExtra("incoming_number")
    if state == "RINGING":
        with _lock:
            ring = _call["ring"]
            if number:
                if _call["handled"] and _call["number"] == str(number):
                    return                      # duplicate broadcast
                _call.update(handled=True, number=str(number))
            else:
                if _call["handled"] or _call["pending"]:
                    return
                _call["pending"] = True
        if number:
            threading.Thread(target=handle_call, args=(str(number), ring), daemon=True).start()
        else:
            threading.Thread(target=_wait_for_number, args=(ring,), daemon=True).start()
    elif state == "IDLE":
        with _lock:
            _call.update(ring=_call["ring"] + 1, handled=False, pending=False, number="")


# ====================================================================== main
def main():
    global notifier
    notifier = Notifier()
    sms_ok = register(["android.provider.Telephony.SMS_RECEIVED"], on_sms)
    call_ok = register(["android.intent.action.PHONE_STATE"], on_phone_state)
    log("started. sms receiver:", sms_ok, "| call receiver:", call_ok)
    while True:
        time.sleep(30)


main()
