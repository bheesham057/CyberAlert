document.addEventListener("DOMContentLoaded", () => {

    const API_URL = "/api/hardware/status";
    const demoButton = document.getElementById("hardwareDemoBtn");
    const offlineBadge = document.querySelector(".offline-badge");
    const lastConnection = document.querySelector(".connection-info h3");
    const hardwareCards = document.querySelectorAll(".hardware-card");
    const alertTag = document.querySelector(".alert-tag");
    const alertTitle = document.querySelector(".alert-content h3");
    const alertDescription = document.querySelector(".alert-content p");
    const communicationItems = document.querySelectorAll(".communication-item strong");

    if (!demoButton || !offlineBadge || !lastConnection || hardwareCards.length < 4) {
        console.error("Hardware Monitor: Required HTML elements are missing.");
        return;
    }

    let demoMode = false;

    function updateCard(index, value, label) {
        const card = hardwareCards[index];
        if (!card) return;
        const heading = card.querySelector("h2");
        const status = card.querySelector(".status-label");
        if (heading) heading.textContent = value;
        if (status) status.textContent = label;
    }

    function showOfflineState() {
        offlineBadge.innerHTML = '<span class="status-dot"></span> Offline';
        lastConnection.textContent = "Not connected yet";
        updateCard(0, "OFF", "Inactive");
        updateCard(1, "OFF", "Inactive");
        updateCard(2, "Disconnected", "Waiting for device");
        updateCard(3, "Unknown", "No data received");
        if (alertTag) alertTag.textContent = "NO ALERT";
        if (alertTitle) alertTitle.textContent = "No security alert received";
        if (alertDescription) alertDescription.textContent = "No security alert is currently available.";
        if (communicationItems.length >= 4) {
            communicationItems[0].textContent = "ESP32 DevKit V1";
            communicationItems[1].textContent = "WIFI / HTTP API";
            communicationItems[2].textContent = "Not available";
            communicationItems[3].textContent = "Waiting";
        }
    }

    function showDemoState() {
        offlineBadge.innerHTML = '<span class="status-dot"></span> Demo Connected';
        lastConnection.textContent = "Simulated connection";
        updateCard(0, "ON", "Demo active");
        updateCard(1, "ON", "Demo active");
        updateCard(2, "Connected", "Simulated connection");
        updateCard(3, "Good", "Sample data only");
        if (alertTag) alertTag.textContent = "DEMO ALERT";
        if (alertTitle) alertTitle.textContent = "Sample security alert";
        if (alertDescription) alertDescription.textContent = "This is a demonstration alert.";
        if (communicationItems.length >= 4) {
            communicationItems[0].textContent = "ESP32 DevKit V1 (Demo)";
            communicationItems[1].textContent = "Simulated connection";
            communicationItems[2].textContent = "Sample data";
            communicationItems[3].textContent = "Demo mode";
        }
    }

    function formatLastSeen(value) {
        if (!value) return "No previous connection";
        const date = new Date(value.replace(" ", "T"));
        if (Number.isNaN(date.getTime())) return value;
        return date.toLocaleString();
    }

    function updateHardwareUI(data) {
        if (!data || data.status !== "success" || !data.device) {
            throw new Error("Invalid hardware API response.");
        }

        const device = data.device;
        const isOnline = device.connection_status?.toLowerCase() === "online";

        offlineBadge.innerHTML = isOnline
            ? '<span class="status-dot"></span> Online'
            : '<span class="status-dot"></span> Offline';

        lastConnection.textContent = formatLastSeen(device.last_seen);

        updateCard(0, device.led_status || "OFF",
            device.led_status === "ON" ? "Active" : "Inactive");
        updateCard(1, device.buzzer_status || "OFF",
            device.buzzer_status === "ON" ? "Active" : "Inactive");
        updateCard(2, isOnline ? "Connected" : "Disconnected",
            isOnline ? "API reports online" : "Device offline");
        updateCard(3, isOnline ? "Good" : "Offline",
            isOnline ? "Status received" : "No live device connection");

        if (communicationItems.length >= 4) {
            communicationItems[0].textContent = device.device_name || "ESP32 DevKit V1";
            communicationItems[1].textContent = "WIFI / HTTP API";
            communicationItems[2].textContent = device.last_seen || "Not available";
            communicationItems[3].textContent = isOnline ? "API reports online" : "Offline";
        }

        const alert = data.latest_alert;

        if (alert) {
            if (alertTag) alertTag.textContent = (alert.risk_level || "UNKNOWN").toUpperCase();
            if (alertTitle) alertTitle.textContent = alert.alert_type || "Security Alert";

            if (alertDescription) {
                let desc = alert.message || "Security alert recorded.";
                if (alert.phone_number) {
                    desc += ` | Number: ${alert.phone_number}`;
                }
                alertDescription.textContent = desc;
            }
        } else {
            if (alertTag) alertTag.textContent = "NO ALERT";
            if (alertTitle) alertTitle.textContent = "No security alert received";
            if (alertDescription) alertDescription.textContent = "No security alert is currently available.";
        }
    }

    async function loadHardwareStatus() {
        if (demoMode) return;
        try {
            const response = await fetch(API_URL);
            if (!response.ok) throw new Error(`Server error: ${response.status}`);
            const data = await response.json();
            updateHardwareUI(data);
        } catch (error) {
            console.error("Hardware API Error:", error);
            if (!demoMode) {
                offlineBadge.innerHTML = '<span class="status-dot"></span> API Error';
                updateCard(2, "Unavailable", "Cannot reach backend");
                updateCard(3, "Unknown", "API connection failed");
            }
        }
    }

    demoButton.addEventListener("click", async () => {
        demoMode = !demoMode;
        if (demoMode) {
            showDemoState();
            demoButton.textContent = "Stop Demo";
        } else {
            demoButton.textContent = "Run Demo";
            await loadHardwareStatus();
        }
    });

    loadHardwareStatus();
    setInterval(() => { if (!demoMode) loadHardwareStatus(); }, 5000);

    console.log("CyberAlert Hardware Monitor connected to Flask API.");
});