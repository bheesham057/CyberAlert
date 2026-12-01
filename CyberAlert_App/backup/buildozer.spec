[app]
title = CyberAlert
package.name = cyberalert
package.domain = org.cyber
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ico
version = 1.2

requirements = python3,kivy==2.3.0,kivymd==2.0.1.dev0,materialyoucolor,exceptiongroup,asyncgui,asynckivy,pillow,requests,urllib3,chardet,idna,certifi,pyjnius,android

orientation = portrait
fullscreen = 0

# Run make_icon.py first (creates icon.png from cyberalert.ico)
icon.filename = %(source.dir)s/icon.png

# Internet for Flask + Bluetooth for ESP32
android.permissions = INTERNET,BLUETOOTH,BLUETOOTH_ADMIN,BLUETOOTH_CONNECT,BLUETOOTH_SCAN,ACCESS_FINE_LOCATION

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
