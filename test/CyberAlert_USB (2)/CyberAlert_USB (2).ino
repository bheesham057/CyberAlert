
#include <ArduinoJson.h>
#include <LiquidCrystal.h>
#include <BluetoothSerial.h>

// LCD pins: RS, E, D4, D5, D6, D7
LiquidCrystal lcd(21, 22, 18, 19, 23, 25);

#define RED_LED    26
#define BLUE_LED   27
#define GREEN_LED  32
#define BUZZER     33

const char* DEVICE_NAME = "ESP32 Devkit v1";
const unsigned long HIGH_RISK_DISPLAY_TIME = 10000;
const unsigned long OTHER_DISPLAY_TIME = 7000;
const unsigned long SCROLL_DELAY_MS = 350;
const unsigned long LCD_UPDATE_DELAY_MS = 2;

// USB serial protocol
const unsigned long USB_BAUD_RATE = 115200;
String usbRx = "";
const size_t USB_RX_LIMIT = 600;

// Bluetooth is retained as an optional feature on classic ESP32 boards.
BluetoothSerial SerialBT;
bool btReady = false;
String btRx = "";

bool resultVisible = false;
bool buzzerActive = false;
String currentRisk = "None";
String currentAlert = "Waiting for scan";
String currentPhone = "";
unsigned long resultStartTime = 0;
unsigned long currentDisplayTime = OTHER_DISPLAY_TIME;

String scrollBuffer = "";
int scrollPos = 0;
unsigned long lastScroll = 0;
bool scrollActive = false;

void sendUsbEvent(const char* type, const String& detail = "") {
  JsonDocument doc;
  doc["type"] = type;
  if (detail.length() > 0) doc["detail"] = detail;
  serializeJson(doc, Serial);
  Serial.println();
}

void sendUsbStatus() {
  JsonDocument doc;
  doc["type"] = "STATUS";
  doc["device_name"] = DEVICE_NAME;
  doc["risk"] = currentRisk;
  doc["result_visible"] = resultVisible;
  doc["buzzer"] = buzzerActive ? "ON" : "OFF";
  doc["transport"] = "USB";
  serializeJson(doc, Serial);
  Serial.println();
}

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

void startScroll(const String& longText) {
  scrollBuffer = longText + "   ";
  scrollPos = 0;
  scrollActive = true;
  lastScroll = millis();
}

void stopScroll() {
  scrollActive = false;
  scrollBuffer = "";
}

void btSend(const String& message) {
  if (btReady && SerialBT.hasClient()) {
    String clean = message;
    clean.replace("\r", " ");
    clean.replace("\n", " ");
    SerialBT.println(clean);
  }
}

void showRisk(String risk, String alertMsg, String phoneNumber) {
  risk.trim();
  risk.toLowerCase();

  if (risk == "high") risk = "High";
  else if (risk == "medium") risk = "Medium";
  else if (risk == "low" || risk == "no obvious indicators") risk = "Low";
  else risk = "Unknown";

  allLedsOff();
  buzzerOff();
  stopScroll();

  if (risk == "High") {
    digitalWrite(RED_LED, HIGH);
    digitalWrite(BUZZER, HIGH);
    buzzerActive = true;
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

  currentRisk = risk;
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
  resultVisible = true;

  btSend("ALERT: Risk " + risk + " - " + line2);
  sendUsbEvent("ALERT_DISPLAYED", risk);
}

void resetDisplay() {
  allLedsOff();
  buzzerOff();
  stopScroll();

  lcdWriteLine(0, "CyberAlert");
  lcdWriteLine(1, "USB CONNECTED");

  currentRisk = "None";
  currentAlert = "Waiting for scan";
  currentPhone = "";
  resultVisible = false;

  sendUsbEvent("DISPLAY_CLEARED");
}

void handleUsbCommand(String line) {
  line.trim();
  if (line.length() == 0) return;

  JsonDocument doc;
  DeserializationError error = deserializeJson(doc, line);

  if (error) {
    JsonDocument reply;
    reply["type"] = "ERROR";
    reply["message"] = "Invalid JSON. Send one JSON object per line.";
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
    String risk = doc["risk"] | "Unknown";
    String message = doc["message"] | "CyberAlert scan result";
    String phone = doc["phone_number"] | "";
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

void handleBluetooth() {
  if (!btReady) return;

  while (SerialBT.available()) {
    char c = (char)SerialBT.read();
    if (c == '\n' || c == '\r') {
      btRx.trim();
      if (btRx == "PING") btSend("PONG");
      else if (btRx == "STATUS") btSend("Risk: " + currentRisk);
      else if (btRx.length() > 0) btSend("Unknown command");
      btRx = "";
    } else if (btRx.length() < 64) {
      btRx += c;
    }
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
  scrollPos++;
  if (scrollPos >= scrollBuffer.length()) scrollPos = 0;
}

void setup() {
  Serial.begin(USB_BAUD_RATE);

  pinMode(RED_LED, OUTPUT);
  pinMode(BLUE_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  allLedsOff();
  buzzerOff();

  lcd.begin(16, 2);
  lcdWriteLine(0, "CyberAlert");
  lcdWriteLine(1, "USB Starting...");

  // Bluetooth is optional; USB works independently.
  btReady = SerialBT.begin("@bheesham057_CyberAlert-ESP32");

  delay(800);
  sendUsbEvent("READY", "USB Serial ready at 115200 baud");
  sendUsbEvent("INSTRUCTIONS", "Send JSON: PING, STATUS, CLEAR, or ALERT");
  lcdWriteLine(0, "CyberAlert");
  lcdWriteLine(1, "USB CONNECTED");
}

void loop() {
  handleUsbSerial();
  handleBluetooth();
  updateScroll();

  if (resultVisible && millis() - resultStartTime >= currentDisplayTime) {
    resetDisplay();
  }
}
