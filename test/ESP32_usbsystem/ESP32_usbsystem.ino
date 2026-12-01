#include <ArduinoJson.h>
#include <LiquidCrystal.h>
#include <BluetoothSerial.h>

// ---------------- LCD (fixed pins) ----------------
LiquidCrystal lcd(21, 22, 18, 19, 23, 25);

// ---------------- Outputs ----------------
#define RED_LED    26
#define BLUE_LED   27
#define GREEN_LED  32
#define BUZZER     33

// ---------------- Config ----------------
const char* DEVICE_NAME              = "ESP32 Devkit v1";
const unsigned long HIGH_RISK_DISPLAY_TIME = 10000;
const unsigned long OTHER_DISPLAY_TIME     = 7000;
const unsigned long SCROLL_DELAY_MS        = 350;
const unsigned long LCD_UPDATE_DELAY_MS    = 2;

// ---------------- Beep pattern ----------------
const unsigned long BEEP_ON_MS  = 250;
const unsigned long BEEP_OFF_MS = 250;
bool          buzzerBeeping   = false;
bool          buzzerPinState  = false;
unsigned long lastBeepToggle  = 0;

// ---------------- USB serial protocol ----------------
const unsigned long USB_BAUD_RATE = 115200;
String usbRx = "";
const size_t USB_RX_LIMIT = 600;

// ---------------- Bluetooth (optional, kept) ----------------
BluetoothSerial SerialBT;
bool   btReady = false;
String btRx    = "";

// ---------------- State ----------------
bool   resultVisible = false;
bool   buzzerActive  = false;
String currentRisk   = "None";
String currentAlert  = "Waiting for scan";
String currentPhone  = "";
unsigned long resultStartTime     = 0;
unsigned long currentDisplayTime  = OTHER_DISPLAY_TIME;

String scrollBuffer = "";
int    scrollPos    = 0;
unsigned long lastScroll = 0;
bool   scrollActive = false;

// ============================================================
// LED / Buzzer helpers
// ============================================================
void allLedsOff() {
  digitalWrite(RED_LED, LOW);
  digitalWrite(BLUE_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
}

void startBeep() {
  buzzerBeeping  = true;
  buzzerPinState = true;
  digitalWrite(BUZZER, HIGH);
  buzzerActive   = true;
  lastBeepToggle = millis();
}

void stopBeep() {
  buzzerBeeping  = false;
  buzzerPinState = false;
  digitalWrite(BUZZER, LOW);
  buzzerActive   = false;
}

// Call in loop() — non-blocking beep-beeP
void updateBuzzer() {
  if (!buzzerBeeping) return;
  unsigned long now = millis();
  unsigned long interval = buzzerPinState ? BEEP_ON_MS : BEEP_OFF_MS;
  if (now - lastBeepToggle >= interval) {
    lastBeepToggle = now;
    buzzerPinState = !buzzerPinState;
    digitalWrite(BUZZER, buzzerPinState ? HIGH : LOW);
  }
}

// ============================================================
// LCD helpers
// ============================================================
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

void startScroll(const String& longText) {
  scrollBuffer = longText + "   ";
  scrollPos    = 0;
  scrollActive = true;
  lastScroll   = millis();
}

void stopScroll() {
  scrollActive = false;
  scrollBuffer = "";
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
  scrollPos++;
  if (scrollPos >= scrollBuffer.length()) scrollPos = 0;
}

// ============================================================
// USB event senders
// ============================================================
void sendUsbEvent(const char* type, const String& detail = "") {
  JsonDocument doc;
  doc["type"] = type;
  if (detail.length() > 0) doc["detail"] = detail;
  serializeJson(doc, Serial);
  Serial.println();
}

void sendUsbStatus() {
  JsonDocument doc;
  doc["type"]            = "STATUS";
  doc["device_name"]     = DEVICE_NAME;
  doc["risk"]            = currentRisk;
  doc["result_visible"]  = resultVisible;
  doc["buzzer"]          = buzzerActive ? "ON" : "OFF";
  doc["transport"]       = "USB";
  serializeJson(doc, Serial);
  Serial.println();
}

// ============================================================
// Show / Reset result
// ============================================================
void showRisk(String risk, String alertMsg, String phoneNumber) {
  risk.trim();
  String r = risk;
  r.toLowerCase();

  if (r == "high") risk = "High";
  else if (r == "medium") risk = "Medium";
  else if (r == "low" || r == "no obvious indicators") risk = "Low";
  else risk = "Unknown";

  allLedsOff();
  stopBeep();
  stopScroll();

  if (risk == "High") {
    digitalWrite(RED_LED, HIGH);
    startBeep();
    currentDisplayTime = HIGH_RISK_DISPLAY_TIME;
  } else if (risk == "Medium") {
    digitalWrite(BLUE_LED, HIGH);
    currentDisplayTime = OTHER_DISPLAY_TIME;
  } else if (risk == "Low") {
    digitalWrite(GREEN_LED, HIGH);
    currentDisplayTime = OTHER_DISPLAY_TIME;
  } else {
    currentDisplayTime = OTHER_DISPLAY_TIME;
  }

  currentRisk  = risk;
  currentAlert = alertMsg;
  currentPhone = phoneNumber;

  String line1 = "Risk: " + risk;
  lcdWriteLine(0, line1);

  String line2 = phoneNumber.length() > 0 ? phoneNumber : alertMsg;
  if (line2.length() == 0) line2 = "Alert received";

  if (line2.length() > 16) {
    lcd.setCursor(0, 1);
    lcd.print(line2.substring(0, 16));
    startScroll(line2);
  } else {
    lcdWriteLine(1, line2);
  }

  resultStartTime = millis();
  resultVisible   = true;

  sendUsbEvent("ALERT_DISPLAYED", risk);
}

void resetDisplay() {
  allLedsOff();
  stopBeep();
  stopScroll();

  lcdWriteLine(0, "CyberAlert");
  lcdWriteLine(1, "USB CONNECTED");

  currentRisk   = "None";
  currentAlert  = "Waiting for scan";
  currentPhone  = "";
  resultVisible = false;

  sendUsbEvent("DISPLAY_CLEARED");
}

// ============================================================
// USB command handler
// ============================================================
void handleUsbCommand(String line) {
  line.trim();
  if (line.length() == 0) return;

  JsonDocument doc;
  DeserializationError error = deserializeJson(doc, line);

  if (error) {
    JsonDocument reply;
    reply["type"]    = "ERROR";
    reply["message"] = "Invalid JSON";
    serializeJson(reply, Serial);
    Serial.println();
    return;
  }

  String command = doc["type"] | "";
  command.toUpperCase();

  if (command == "PING") {
    sendUsbEvent("PONG");
  } else if (command == "STATUS") {
    sendUsbStatus();
  } else if (command == "CLEAR") {
    resetDisplay();
    sendUsbEvent("ACK", "CLEAR");
  } else if (command == "ALERT") {
    String risk    = doc["risk"]         | "Unknown";
    String message = doc["message"]      | "CyberAlert scan result";
    String phone   = doc["phone_number"] | "";
    showRisk(risk, message, phone);
    sendUsbEvent("ACK", "ALERT");
  } else {
    sendUsbEvent("ERROR", "Unknown command type");
  }
}

void handleUsbSerial() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') {
      handleUsbCommand(usbRx);
      usbRx = "";
    } else if (c != '\r') {
      if (usbRx.length() < USB_RX_LIMIT) {
        usbRx += c;
      } else {
        usbRx = "";
        sendUsbEvent("ERROR", "Input line too long");
      }
    }
  }
}

// ============================================================
// Bluetooth (optional)
// ============================================================
void btSend(const String& message) {
  if (btReady && SerialBT.hasClient()) {
    String clean = message;
    clean.replace("\r", " ");
    clean.replace("\n", " ");
    SerialBT.println(clean);
  }
}

void handleBluetooth() {
  if (!btReady) return;
  while (SerialBT.available()) {
    char c = (char)SerialBT.read();
    if (c == '\n' || c == '\r') {
      btRx.trim();
      if (btRx == "PING")        btSend("PONG");
      else if (btRx == "STATUS") btSend("Risk: " + currentRisk);
      else if (btRx.length() > 0) btSend("Unknown command");
      btRx = "";
    } else if (btRx.length() < 64) {
      btRx += c;
    }
  }
}

// ============================================================
// SETUP
// ============================================================
void setup() {
  Serial.begin(USB_BAUD_RATE);

  pinMode(RED_LED,   OUTPUT);
  pinMode(BLUE_LED,  OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(BUZZER,    OUTPUT);

  allLedsOff();
  stopBeep();

  lcd.begin(16, 2);
  lcdWriteLine(0, "CyberAlert");
  lcdWriteLine(1, "USB Starting...");

  // Bluetooth optional
  btReady = SerialBT.begin("@bheesham057_CyberAlert-ESP32");

  delay(800);

  sendUsbEvent("READY", "USB Serial ready at 115200 baud");
  sendUsbEvent("INSTRUCTIONS",
               "Send JSON lines: PING, STATUS, CLEAR, ALERT");

  lcdWriteLine(0, "CyberAlert");
  lcdWriteLine(1, "USB CONNECTED");
}

// ============================================================
// LOOP
// ============================================================
void loop() {
  handleUsbSerial();
  handleBluetooth();
  updateScroll();
  updateBuzzer();          // <-- beep-beeP

  if (resultVisible &&
      millis() - resultStartTime >= currentDisplayTime) {
    resetDisplay();
  }
}

// ============================================================
// ==================  WIFI BACKUP CODE  ======================
// ============================================================
// Neeche aapka purana WiFi + mDNS + HTTP code hai.
// Zaroorat par #if 0 ko #if 1 kar dein aur USB block ko disable
// kar dein (dono saath chalane ke liye carefully merge karein).
// ============================================================
#if 0

#include <WiFi.h>
#include <WiFiManager.h>
#include <HTTPClient.h>
#include <ESPmDNS.h>
#include "../config.h"

unsigned long lastReconnectAttempt = 0;
unsigned long lastCheck            = 0;
String lastAlertCreatedAt = "";
String lastAlertMessage   = "";
String resolvedServerUrl  = "";

void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFiManager wm;
  wm.setConfigPortalTimeout(0);
  wm.setConnectTimeout(20);
  lcdWriteLine(0, "WiFi Checking");
  lcdWriteLine(1, "");
  bool connected = wm.autoConnect(WIFI_AP_NAME, WIFI_AP_PASS);
  if (connected) {
    lcdWriteLine(0, "WiFi Connected");
    lcdWriteLine(1, "CyberAlert Ready");
  } else {
    lcdWriteLine(0, "WiFi Failed");
    lcdWriteLine(1, "Check Config");
  }
}

void reconnectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;
  if (millis() - lastReconnectAttempt >= RECONNECT_INTERVAL) {
    lastReconnectAttempt = millis();
    WiFi.reconnect();
  }
}

String resolveServer() {
  if (WiFi.status() != WL_CONNECTED) return FALLBACK_URL;
  IPAddress ip = MDNS.queryHost(SERVER_HOST);
  if (ip != IPAddress(0, 0, 0, 0)) {
    return "http://" + ip.toString() + ":" + String(SERVER_PORT);
  }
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
  http.POST(payload);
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
      if (alertData.isNull()) { sendDeviceStatus(); return; }
      String risk = alertData["risk_level"] | "None";
      if (risk == "No obvious indicators") risk = "Low";
      String alert     = alertData["message"]      | "";
      String createdAt = alertData["created_at"]   | "";
      String phone     = alertData["phone_number"] | "";
      bool newAlert = (createdAt != "" &&
                      (createdAt != lastAlertCreatedAt ||
                       alert != lastAlertMessage));
      if (newAlert) {
        lastAlertCreatedAt = createdAt;
        lastAlertMessage   = alert;
        showRisk(risk, alert, phone);
      }
      sendDeviceStatus();
    }
  } else {
    http.end();
    resolvedServerUrl = resolveServer();
  }
}

#endif // WIFI BACKUP