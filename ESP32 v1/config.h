#ifndef CONFIG_H
#define CONFIG_H

// ==========================================
// mDNS Server Configuration
// ==========================================
#define SERVER_HOST     "cyberalert.local"
#define SERVER_PORT     5000
#define SERVER_URL      "http://cyberalert.local:5000"

// Fallback if mDNS resolve fails
#define FALLBACK_URL    "http://192.168.100.150:5000"

// ==========================================
// WiFiManager Configuration
// ==========================================
#define WIFI_AP_NAME    "@Bheesham057"
#define WIFI_AP_PASS    "CyberAlert057"

// ==========================================
// Timing Configuration (milliseconds)
// ==========================================
#define CHECK_INTERVAL          3000    // Server poll every 3s
#define RECONNECT_INTERVAL      10000   // WiFi reconnect attempt
#define HIGH_RISK_DISPLAY_TIME  20000   // 20s for High risk
#define OTHER_DISPLAY_TIME      15000   // 15s for others

// ==========================================
// LCD Scroll Speed
// ==========================================
#define SCROLL_DELAY_MS         350     // Medium speed
#define LCD_UPDATE_DELAY_MS     50      // Prevent weird characters

#endif