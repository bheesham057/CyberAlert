[app]
title = CyberAlert
package.name = cyberalert
package.domain = org.cyber
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ico
source.exclude_dirs = backup, .buildozer, bin, __pycache__
version = 1.3

requirements = python3,kivy==2.3.1,kivymd==1.2.0,pillow,requests,urllib3,chardet,idna,certifi,pyjnius,android,plyer

orientation = portrait
fullscreen = 0

# Run make_icon.py first (creates icon.png from cyberalert.ico)
icon.filename = %(source.dir)s/icon.png

# Internet for Flask + Bluetooth for ESP32
android.permissions = INTERNET,BLUETOOTH,BLUETOOTH_ADMIN,BLUETOOTH_CONNECT,BLUETOOTH_SCAN,ACCESS_FINE_LOCATION,CAMERA,RECEIVE_SMS,READ_PHONE_STATE,READ_CALL_LOG,READ_CONTACTS,POST_NOTIFICATIONS,FOREGROUND_SERVICE,FOREGROUND_SERVICE_SPECIAL_USE

# Background protection (auto SMS scan + call alert) runs as a foreground service
services = guard:service/guard.py:foreground:sticky:foregroundServiceType=specialUse

# Backend uses http:// -> allow cleartext traffic on Android 9+
android.manifest.application_arguments = android:usesCleartextTraffic="true"

# Google ML Kit = QR camera scanner + QR from photo (needs Google Play services on the phone)
android.enable_androidx = True
android.gradle_dependencies = com.google.android.gms:play-services-code-scanner:16.1.0,com.google.mlkit:barcode-scanning:17.3.0

android.api = 34
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
