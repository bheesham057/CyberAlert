
const API_BASE = "http://127.0.0.1:5000/api";

// Dashboard elements
const totalScansElement = document.getElementById("totalScans");
const safeResultsElement = document.getElementById("safeResults");
const suspiciousResultsElement = document.getElementById("suspiciousResults");
const highRiskResultsElement = document.getElementById("highRiskResults");

const recentScansElement = document.getElementById("recentScans");

const securityStatusTitle = document.getElementById("securityStatusTitle");
const securityStatusDescription = document.getElementById("securityStatusDescription");
const securityScore = document.getElementById("securityScore");
const securityRating = document.getElementById("securityRating");


// Smooth number count-up animation
function animateCounter(element, targetValue, duration = 1200) {
    if (!element) return;

    const target = Number(targetValue) || 0;
    const startTime = performance.now();

    function updateCounter(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);

        // Smooth ease-out effect
        const easedProgress = 1 - Math.pow(1 - progress, 3);

        const currentValue = Math.floor(target * easedProgress);

        element.textContent = currentValue.toLocaleString();

        if (progress < 1) {
            requestAnimationFrame(updateCounter);
        } else {
            element.textContent = target.toLocaleString();
        }
    }

    requestAnimationFrame(updateCounter);
}


// Fetch dashboard statistics
async function loadDashboardStats() {
    try {
        const response = await fetch(`${API_BASE}/dashboard/stats`);

        if (!response.ok) {
            throw new Error("Unable to load dashboard statistics.");
        }

        const data = await response.json();

        const stats = data.risk_stats || {};

        // Animate dashboard statistics
        animateCounter(totalScansElement, data.total_scans ?? 0);

        animateCounter(
            safeResultsElement,
            stats.no_obvious_indicators ?? 0
        );

        animateCounter(
            suspiciousResultsElement,
            stats.medium ?? 0
        );

        animateCounter(
            highRiskResultsElement,
            stats.high ?? 0
        );
        updateSecurityStatus(stats);

    } catch (error) {
        console.error("Dashboard statistics error:", error);
        securityStatusTitle.textContent = "Backend Connection Error";
        securityStatusDescription.textContent =
            "Unable to load dashboard data. Check your Flask server.";
    }
}


// Update overall security status
function updateSecurityStatus(stats) {
    const high = Number(stats.high || 0);
    const medium = Number(stats.medium || 0);

    if (high > 0) {
        securityStatusTitle.textContent = "High-Risk Activity Detected";
        securityStatusDescription.textContent =
            `${high} high-risk scan result(s) recorded. Review your security alerts.`;

        securityScore.textContent = high;
        securityRating.textContent = "High Risk";
    }
    else if (medium > 0) {
        securityStatusTitle.textContent = "Suspicious Activity Detected";
        securityStatusDescription.textContent =
            `${medium} medium-risk scan result(s) recorded. Review them carefully.`;

        securityScore.textContent = medium;
        securityRating.textContent = "Needs Attention";
    }
    else {
        securityStatusTitle.textContent = "No High or Medium Risk Recorded";
        securityStatusDescription.textContent =
            "No high or medium-risk results are currently recorded. This does not prove everything is safe.";

        securityScore.textContent = "OK";
        securityRating.textContent = "No Alerts Recorded";
    }
}


// Fetch recent scan history
async function loadRecentScans() {
    try {
        const response = await fetch(`${API_BASE}/history`);

        if (!response.ok) {
            throw new Error("Unable to load scan history.");
        }

        const data = await response.json();

        const scans = data.scans || data.history || [];

        if (!scans.length) {
            recentScansElement.textContent = "No scans available yet.";
            return;
        }

        recentScansElement.replaceChildren();

        scans.slice(0, 4).forEach(scan => {
            const item = document.createElement("div");
            item.className = "recent-item";

            const icon = document.createElement("div");
            icon.className = "recent-icon";

            const details = document.createElement("div");
            details.className = "recent-details";

            const name = document.createElement("strong");
            name.textContent = `${scan.scan_type || "Scan"} #${scan.scan_id}`;

            const time = document.createElement("small");
            time.textContent =
                `${scan.scan_type || "Scanner"} · ${scan.created_at || "Unknown time"}`;

            const badge = document.createElement("span");
            badge.className = "result-badge";

            const risk = scan.risk_level || "Unknown";
            badge.textContent = risk;

            if (risk === "High") {
                badge.classList.add("danger");
                icon.textContent = "!";
            } else if (risk === "Medium") {
                badge.classList.add("warning");
                icon.textContent = "⚠";
            } else if (risk === "No obvious indicators") {
                badge.classList.add("safe");
                icon.textContent = "✓";
            } else {
                badge.classList.add("warning");
                icon.textContent = "•";
            }

            details.append(name, time);
            item.append(icon, details, badge);
            recentScansElement.appendChild(item);
        });

    } catch (error) {
        console.error("Recent scans error:", error);
        recentScansElement.textContent =
            "Unable to load recent scans. Check your backend connection.";
    }
}


// Fetch live security alerts
async function loadSecurityAlerts() {
    try {
        const response = await fetch(`${API_BASE}/alerts`);

        if (!response.ok) {
            throw new Error("Unable to load security alerts.");
        }

        const data = await response.json();
        const alerts = data.alerts || [];

        const alertsContainer =
            document.getElementById("securityAlerts");

        if (!alertsContainer) return;

        alertsContainer.replaceChildren();

        if (alerts.length === 0) {
            const emptyMessage = document.createElement("p");
            emptyMessage.textContent = "No security alerts recorded yet.";
            alertsContainer.appendChild(emptyMessage);
            return;
        }

        alerts.slice(0, 4).forEach(alert => {
            const item = document.createElement("div");
            item.className = "recent-item";

            const icon = document.createElement("div");
            icon.className = "recent-icon";
            icon.textContent = "⚠";

            const details = document.createElement("div");
            details.className = "recent-details";

            const title = document.createElement("strong");
            title.textContent = alert.alert_type || "Security Alert";

            const message = document.createElement("small");
            message.textContent =
                `${alert.message || "High-risk activity detected"} · ${alert.created_at || ""}`;

            const badge = document.createElement("span");
            badge.className = "result-badge danger";
            badge.textContent = alert.risk_level || "High";

            details.append(title, message);
            item.append(icon, details, badge);

            alertsContainer.appendChild(item);
        });

    } catch (error) {
        console.error("Security alerts error:", error);

        const alertsContainer =
            document.getElementById("securityAlerts");

        if (alertsContainer) {
            alertsContainer.textContent =
                "Unable to load security alerts.";
        }
    }
}


// Load dashboard data
async function loadDashboard() {
    await Promise.all([
        loadDashboardStats(),
        loadRecentScans(),
        loadSecurityAlerts()
    ]);
}

// Start dashboard
document.addEventListener("DOMContentLoaded", loadDashboard);
