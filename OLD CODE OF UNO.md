#include <LiquidCrystal.h>

// ESP32 DevKit V1 to qapass LCD connection
// RS = GPIO 21
// E = GPIO 22
// D4 = GPIO 18
// D5 = GPIO 19
// D6 = GPIO 23
// D7 = GPIO 25

LiquidCrystal lcd(21, 22, 18, 19, 23, 25);

void setup() {
  lcd.begin(16, 2);
  
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("finally we Did it!");

  lcd.setCursor(0, 1);
  lcd.print("ESP32 DevKit V1 V1 IS WORKING...");

} 

void loop() {
  // dISPLAY TEST
}












//////////////////// DISPLAY_CODE ETC
#include <LiquidCrystal.h>

// LCD connections
// RS = GPIO 21
// E  = GPIO 22
// D4 = GPIO 18
// D5 = GPIO 19
// D6 = GPIO 23
// D7 = GPIO 25

LiquidCrystal lcd(21, 22, 18, 19, 23, 25);

// LED connections
#define RED_LED   26
#define BLUE_LED  27
#define GREEN_LED 32

void setup() {

  // LED setup
  pinMode(RED_LED, OUTPUT);
  pinMode(BLUE_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);

  // LCD setup
  lcd.begin(16, 2);
  lcd.clear();

  lcd.setCursor(0, 0);
  lcd.print("Finally We Did!");

  lcd.setCursor(0, 1);
  lcd.print("ESP32 DevKit V1 V1 WORKING");

  // All LEDs OFF initially
  digitalWrite(RED_LED, LOW);
  digitalWrite(BLUE_LED, LOW);
  digitalWrite(GREEN_LED, LOW);

}

void loop() {

  // RED LED
  digitalWrite(RED_LED, HIGH);
  digitalWrite(BLUE_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
  delay(2000);

  // BLUE LED
  digitalWrite(RED_LED, LOW);
  digitalWrite(BLUE_LED, HIGH);
  digitalWrite(GREEN_LED, LOW);
  delay(2000);

  // GREEN LED
  digitalWrite(RED_LED, LOW);
  digitalWrite(BLUE_LED, LOW);
  digitalWrite(GREEN_LED, HIGH);
  delay(2000);

  // ALL LEDs OFF
  digitalWrite(RED_LED, LOW);
  digitalWrite(BLUE_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
  delay(2000);

}
























<!-- SECOND WORRY CHANGED -->

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <LiquidCrystal.h>
#include "../config.h"

// LCD pins: RS, E, D4, D5, D6, D7
LiquidCrystal lcd(21, 22, 18, 19, 23, 25);

// LED pins
#define RED_LED   26
#define BLUE_LED  27
#define GREEN_LED 32

// Active buzzer pin
#define BUZZER 33

const char* DEVICE_NAME = "ESP32 DevKit V1";

// Server checking interval: 3 seconds
unsigned long lastCheck = 0;
const unsigned long CHECK_INTERVAL = 3000;

// Automatic result clear: 45 seconds
unsigned long resultStartTime = 0;
const unsigned long RESULT_DISPLAY_TIME = 45000;

bool resultVisible = false;
bool buzzerActive = false;

// Current scan information
String currentRisk = "None";
String currentAlert = "Waiting for scan";

// Remember the last processed alert
String lastAlertCreatedAt = "";
String lastAlertMessage = "";

// Turn OFF all LEDs
void allLedsOff() {
  digitalWrite(RED_LED, LOW);
  digitalWrite(BLUE_LED, LOW);
  digitalWrite(GREEN_LED, LOW);
}

// Turn OFF buzzer
void buzzerOff() {
  digitalWrite(BUZZER, LOW);
  buzzerActive = false;
}

// Show scan result
void showRisk(String risk) {
  allLedsOff();
  buzzerOff();

  lcd.clear();
  lcd.setCursor(0, 0);

  if (risk == "High") {
    digitalWrite(RED_LED, HIGH);

    // High Risk: Activate buzzer
    digitalWrite(BUZZER, HIGH);
    buzzerActive = true;

    lcd.print("Risk: HIGH");
    lcd.setCursor(0, 1);
    lcd.print("Suspicious");
  }
  else if (risk == "Medium") {
    digitalWrite(BLUE_LED, HIGH);

    lcd.print("Risk: MEDIUM");
    lcd.setCursor(0, 1);
    lcd.print("Suspicious");
  }
  else if (risk == "Low") {
    digitalWrite(GREEN_LED, HIGH);

    lcd.print("Risk: LOW");
    lcd.setCursor(0, 1);
    lcd.print("No Issue");
  }
  else {
    lcd.print("Risk: UNKNOWN");
    lcd.setCursor(0, 1);
    lcd.print("Check Result");
  }

  resultStartTime = millis();
  resultVisible = true;
}

// Display waiting screen
void resetDisplay() {
  allLedsOff();
  buzzerOff();

  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("CyberAlert");

  lcd.setCursor(0, 1);
  lcd.print("SCAN NEXT");

  currentRisk = "None";
  currentAlert = "Waiting for scan";

  resultVisible = false;

  Serial.println("Result cleared - SCAN NEXT");
}

// Send ESP32 status to Flask
void sendDeviceStatus() {
  if (WiFi.status() != WL_CONNECTED) {
    return;
  }

  HTTPClient http;

  http.begin(String(SERVER_URL) + "/api/hardware/status");
  http.addHeader("Content-Type", "application/json");

  JsonDocument doc;

  doc["device_name"] = DEVICE_NAME;
  doc["connection_status"] = "Online";
  doc["led_status"] = resultVisible ? "ON" : "OFF";
  doc["buzzer_status"] = buzzerActive ? "ON" : "OFF";

  String payload;
  serializeJson(doc, payload);

  int code = http.POST(payload);

  Serial.print("Status POST: ");
  Serial.println(code);

  http.end();
}

// Check Flask for new alerts
void checkCyberAlert() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi disconnected");
    return;
  }

  HTTPClient http;

  http.begin(String(SERVER_URL) + "/api/hardware/status");

  int code = http.GET();

  if (code == HTTP_CODE_OK) {
    String response = http.getString();

    JsonDocument doc;
    DeserializationError error = deserializeJson(doc, response);

    if (!error) {
      JsonVariant alertData = doc["latest_alert"];

      String risk = alertData["risk_level"] | "None";

      // Convert backend result into ESP32 risk categories
      if (risk == "No obvious indicators") {
        risk = "Low";
      }

      String alert = alertData["message"] | "Waiting for scan";
      String createdAt = alertData["created_at"] | "";

      // Process only a new alert
      bool newAlert =
        createdAt != "" &&
        (createdAt != lastAlertCreatedAt ||
         alert != lastAlertMessage);

      if (newAlert) {
        lastAlertCreatedAt = createdAt;
        lastAlertMessage = alert;

        currentRisk = risk;
        currentAlert = alert;

        showRisk(currentRisk);

        Serial.println("New alert: " + currentRisk);
      }

      sendDeviceStatus();
    }
    else {
      Serial.println("JSON parsing failed");
    }
  }
  else {
    Serial.print("GET failed: ");
    Serial.println(code);
  }

  http.end();
}

// Setup
void setup() {
  Serial.begin(115200);

  pinMode(RED_LED, OUTPUT);
  pinMode(BLUE_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  allLedsOff();
  buzzerOff();

  lcd.begin(16, 2);
  lcd.clear();

  lcd.print("CyberAlert");
  lcd.setCursor(0, 1);
  lcd.print("Starting...");

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.print("Connecting to WiFi");

  unsigned long startAttempt = millis();

  while (WiFi.status() != WL_CONNECTED &&
         millis() - startAttempt < 20000) {
    delay(500);
    Serial.print(".");
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi Connected!");
    Serial.println(WiFi.localIP());

    lcd.clear();
    lcd.print("WiFi Connected");

    lcd.setCursor(0, 1);
    lcd.print("CyberAlert Ready");

    sendDeviceStatus();
  }
  else {
    Serial.println("\nWiFi Connection Failed");

    lcd.clear();
    lcd.print("WiFi Failed");
  }

  // First server check
  lastCheck = millis();
  checkCyberAlert();
}

// Main loop
void loop() {

  // Check for new alerts every 3 seconds
  if (millis() - lastCheck >= CHECK_INTERVAL) {
    lastCheck = millis();
    checkCyberAlert();
  }

  // Automatically clear result after 45 seconds
  if (resultVisible &&
      millis() - resultStartTime >= RESULT_DISPLAY_TIME) {

    resetDisplay();
    sendDeviceStatus();
  }
}
