#include <WiFi.h>
#include <WiFiManager.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <LiquidCrystal.h>
#include <ESPmDNS.h>
#include <BluetoothSerial.h>   
#include "../config.h"

#if !defined(CONFIG_BT_ENABLED) || !defined(CONFIG_BLUEDROID_ENABLED)
#error Bluetooth is not enabled. Select board "ESP32 Dev Module" (classic ESP32 only).
#endif

// LCD Pins (physical fixed)
LiquidCrystal lcd(21, 22, 18, 19, 23, 25);

#define RED_LED   26
#define BLUE_LED  27
#define GREEN_LED 32
#define BUZZER    33

const char* DEVICE_NAME = "ESP32 Devkit v1";

unsigned long lastReconnectAttempt = 0;
unsigned long lastCheck            = 0;
unsigned long resultStartTime      = 0;
unsigned long currentDisplayTime   = OTHER_DISPLAY_TIME;

bool   resultVisible = false;
bool   buzzerActive  = false;
String currentRisk   = "None";
String currentAlert  = "Waiting for scan";
String currentPhone  = "";

String lastAlertCreatedAt = "";
String lastAlertMessage   = "";

String resolvedServerUrl = "";

String scrollBuffer = "";
int    scrollPos    = 0;
unsigned long lastScroll = 0;
bool   scrollActive = false;

void allLedsOff() {
  digitalWrite(RED_LED, LOW);
  digitalWrite(BLUE_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
}

void buzzerOff() {
  digitalWrite(BUZZER, LOW);
  buzzerActive = false;
}

void lcdWriteLine(uint8_t row, String text) {
  if (text.length() < 16) {
    while (text.length() < 16) text += ' ';
  } else {
    text = text.substring(0, 16);
  }
delay(LCD_UPDATE_DELAY_MS);  
lcd.setCursor(0, row);
lcd.print(text);
delay(LCD_UPDATE_DELAY_MS);  
 }

// ---------------------------------------------------------------
// [BT] Bluetooth link to the phone app (pair "@bheesham057_CyberAlert-ESP32" in
//      Android Bluetooth settings first, then connect from the app)
// ---------------------------------------------------------------

BluetoothSerial SerialBT;
bool   btReady = false;
String btRx      = "";

void btSend(const String& text) {
  if (!btReady || !SerialBT.hasClient()) return;
  String clean = text;
  clean.replace("\r", " ");
  clean.replace("\n", " ");
  SerialBT.println(clean);          // one message per line (app reads line by line)
}

void handleBtCommand(String cmd) {
  cmd.trim();
  cmd.toUpperCase();
  if (cmd == "PING") {
    btSend("PONG");
  } else if (cmd == "STATUS") {
    btSend(String("WiFi: ") + (WiFi.status() == WL_CONNECTED ? "OK" : "OFF") +
           " | Risk: " + currentRisk);
  } else {
    btSend("Unknown command: " + cmd);
  }
}

void handleBluetooth() {
  if (!btReady) return;
  while (SerialBT.available()) {
    char c = (char)SerialBT.read();
    if (c == '\n' || c == '\r') {
      if (btRx.length() > 0) handleBtCommand(btRx);
      btRx = "";
    } else if (btRx.length() < 64) {
      btRx += c;
    }
  }
}

void startScroll(String longText) {
  scrollBuffer = longText + "   ";
  scrollPos = 0;
  scrollActive = true;
  lastScroll = millis();
}

void stopScroll() {
  scrollActive = false;
  scrollBuffer = "";
}

void showRisk(String risk, String alertMsg, String phoneNumber) {
  allLedsOff();
  buzzerOff();
  stopScroll();

  if (risk == "High") {
    digitalWrite(RED_LED, HIGH);
    digitalWrite(BUZZER, HIGH);
    buzzerActive = true;
    currentDisplayTime = HIGH_RISK_DISPLAY_TIME;
  }
  else if (risk == "Medium") {
    digitalWrite(BLUE_LED, HIGH);
    currentDisplayTime = OTHER_DISPLAY_TIME;
  }
  else if (risk == "Low") {
    digitalWrite(GREEN_LED, HIGH);
    currentDisplayTime = OTHER_DISPLAY_TIME;
  }
  else {
    currentDisplayTime = OTHER_DISPLAY_TIME;
  }

  String line1;
  if (risk == "High")        line1 = "Risk: HIGH";
  else if (risk == "Medium") line1 = "Risk: MEDIUM";
  else if (risk == "Low")    line1 = "Risk: LOW";
  else                       line1 = "Risk: " + risk;

  lcdWriteLine(0, line1);

  String line2;
  if (phoneNumber.length() > 0 && phoneNumber != "[Phone number not stored]") {
    line2 = phoneNumber;
  } else if (alertMsg.length() > 0) {
    line2 = alertMsg;
  } else {
    line2 = "Suspicious";
  }

  if (line2.length() > 16) {
    lcd.setCursor(0, 1);
    lcd.print(line2.substring(0, 16));
    startScroll(line2);
  } else {
    lcdWriteLine(1, line2);
  }

  resultStartTime = millis();
  resultVisible = true;

  Serial.println("Display: " + line1 + " | " + line2);

  // [BT] send the result to the phone app ("ALERT:" prefix = counted as alert in app)
  if (risk == "High") btSend("ALERT:Risk HIGH - " + line2);
  else                btSend("Risk " + risk + " - " + line2);
}

void resetDisplay() {
  allLedsOff();
  buzzerOff();
  stopScroll();

  lcdWriteLine(0, "CyberAlert");
  lcdWriteLine(1, "SCAN NEXT...");

  currentRisk  = "None";
  currentAlert = "Waiting for scan";
  currentPhone = "";
  resultVisible = false;

  Serial.println("Result cleared - SCAN NEXT");
}

void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);

  WiFiManager wm;
  wm.setConfigPortalTimeout(0);
  wm.setConnectTimeout(20);

  lcdWriteLine(0, "WiFi Checking");
  lcdWriteLine(1, "");

  Serial.println("Starting WiFi Manager...");

  bool connected = wm.autoConnect(WIFI_AP_NAME, WIFI_AP_PASS);

  if (connected) {
    Serial.print("WiFi OK. IP: ");
    Serial.println(WiFi.localIP());
    lcdWriteLine(0, "WiFi Connected");
    lcdWriteLine(1, "CyberAlert Ready");
  } else {
    Serial.println("WiFi Failed");
    lcdWriteLine(0, "WiFi Failed");
    lcdWriteLine(1, "Check Config");
  }
}

void reconnectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;
  if (millis() - lastReconnectAttempt >= RECONNECT_INTERVAL) {
    lastReconnectAttempt = millis();
    Serial.println("WiFi reconnect...");
    WiFi.reconnect();
  }
}

String resolveServer() {
  if (WiFi.status() != WL_CONNECTED) return FALLBACK_URL;

  IPAddress ip = MDNS.queryHost(SERVER_HOST);
  if (ip != IPAddress(0, 0, 0, 0)) {
    String url = "http://" + ip.toString() + ":" + String(SERVER_PORT);
    Serial.println("mDNS resolved: " + url);
    return url;
  }

  Serial.println("mDNS failed, using fallback");
  return FALLBACK_URL;
}

void sendDeviceStatus() {
  if (WiFi.status() != WL_CONNECTED) return;
  if (resolvedServerUrl.length() == 0) return;

  HTTPClient http;
  http.setTimeout(4000);
  http.begin(resolvedServerUrl + "/api/hardware/status");
  http.addHeader("Content-Type", "application/json");

  JsonDocument doc;
  doc["device_name"]       = DEVICE_NAME;
  doc["connection_status"] = "Online";
  doc["led_status"]        = resultVisible ? "ON" : "OFF";
  doc["buzzer_status"]     = buzzerActive ? "ON" : "OFF";

  String payload;
  serializeJson(doc, payload);
  int code = http.POST(payload);
  Serial.print("Status POST: ");
  Serial.println(code);
  http.end();
}

void checkCyberAlert() {
  if (WiFi.status() != WL_CONNECTED) return;
  if (resolvedServerUrl.length() == 0) return;

  HTTPClient http;
  http.setTimeout(4000);
  http.begin(resolvedServerUrl + "/api/hardware/status");

  int code = http.GET();

  if (code == HTTP_CODE_OK) {
    String response = http.getString();
    http.end();

    JsonDocument doc;
    DeserializationError error = deserializeJson(doc, response);

    if (!error) {
      JsonVariant alertData = doc["latest_alert"];

      if (alertData.isNull()) {
        sendDeviceStatus();
        return;
      }

      String risk = alertData["risk_level"] | "None";
      if (risk == "No obvious indicators") risk = "Low";

      String alert = alertData["message"] | "Waiting for scan";
      String createdAt = alertData["created_at"] | "";
      String phone = alertData["phone_number"] | "";

      bool newAlert = (createdAt != "" &&
                      (createdAt != lastAlertCreatedAt ||
                       alert != lastAlertMessage));

      if (newAlert) {
        lastAlertCreatedAt = createdAt;
        lastAlertMessage   = alert;
        currentRisk  = risk;
        currentAlert = alert;
        currentPhone = phone;
        showRisk(currentRisk, currentAlert, currentPhone);
        Serial.println("New alert: " + currentRisk);
      }

      sendDeviceStatus();
    } else {
      Serial.println("JSON parse failed");
    }
  } else {
    Serial.print("GET failed: ");
    Serial.println(code);
    http.end();
    resolvedServerUrl = resolveServer();
  }
}

void updateScroll() {
  if (!scrollActive || scrollBuffer.length() == 0) return;
  if (millis() - lastScroll < SCROLL_DELAY_MS) return;

  lastScroll = millis();

  String window = "";
  for (int i = 0; i < 16; i++) {
    int idx = (scrollPos + i) % scrollBuffer.length();
    window += scrollBuffer[idx];
  }

  lcd.setCursor(0, 1);
  lcd.print(window);
  delay(LCD_UPDATE_DELAY_MS);

  scrollPos++;
  if (scrollPos >= scrollBuffer.length()) scrollPos = 0;
}

void setup() {
  Serial.begin(115200);

  pinMode(RED_LED, OUTPUT);
  pinMode(BLUE_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  allLedsOff();
  buzzerOff();

  lcd.begin(16, 2);
  lcdWriteLine(0, "CyberAlert");
  lcdWriteLine(1, "Starting...");

  // [BT] start Bluetooth before WiFi so it is available even while WiFi portal runs
  btReady = SerialBT.begin("@bheesham057_CyberAlert-ESP32");
  Serial.println(btReady ? "Bluetooth ready: @bheesham057_CyberAlert-ESP32" : "Bluetooth start FAILED");

  connectWiFi();

  if (WiFi.status() == WL_CONNECTED) {
    if (MDNS.begin("cyberalert-client")) {
      Serial.println("mDNS client started");
    }
    resolvedServerUrl = resolveServer();
    sendDeviceStatus();
  }

  lastCheck = millis();
  checkCyberAlert();
}

unsigned long lastLcdReinit = 0;

void loop() {
  reconnectWiFi();
  handleBluetooth();   // [BT] commands from the phone app

  // Re-init LCD every 30s to recover from glitches
  // [FIX] skip while a result is on screen (lcd.begin clears the display)
  if (!resultVisible && millis() - lastLcdReinit > 30000) {
    lastLcdReinit = millis();
    lcd.begin(16, 2);   // re-init
    // phir current display dobara likho
    if (resultVisible) {
      // redraw current risk
    } else {
      lcdWriteLine(0, "CyberAlert");
      lcdWriteLine(1, "SCAN NEXT...");
    }
  }

  if (resolvedServerUrl.length() == 0 && WiFi.status() == WL_CONNECTED) {
    resolvedServerUrl = resolveServer();
  }

  if (WiFi.status() == WL_CONNECTED &&
      millis() - lastCheck >= CHECK_INTERVAL) {
    lastCheck = millis();
    checkCyberAlert();
  }

  if (resultVisible &&
      millis() - resultStartTime >= currentDisplayTime) {
    resetDisplay();
    sendDeviceStatus();
  }

  updateScroll();
}