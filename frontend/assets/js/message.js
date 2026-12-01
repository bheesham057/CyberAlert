
document.addEventListener("DOMContentLoaded", () => {
    // HTML elements
    const messageInput = document.getElementById("messageInput");
    const charCount = document.getElementById("charCount");
    const sampleBtn = document.getElementById("sampleBtn");
    const clearBtn = document.getElementById("clearBtn");
    const analyzeBtn = document.getElementById("analyzeBtn");

    const riskIcon = document.getElementById("riskSymbol");
    const analysisResult = document.getElementById("analysisResult");
    const riskTitle = document.getElementById("riskTitle");
    const riskDescription = document.getElementById("riskDescription");
    const indicatorList = document.getElementById("indicatorList");
    const recommendationList = document.getElementById("recommendationList");

    const API_URL = "http://127.0.0.1:5000/api/scan/message";
    const MAX_LENGTH = 5000;


// ============================================
// CYBERALERT MODULE 01
// THREAT EXPLANATION ENGINE
// ============================================

function getIndicatorExplanation(indicator) {
const text = (
    typeof indicator === "object" && indicator !== null
        ? `${indicator.type || ""} ${indicator.detail || ""} ${indicator.evidence || ""}`
        : String(indicator)
).toLowerCase();

    const explanations = [
        {
            keywords: ["otp", "verification code", "one-time password"],
            explanation: "Requests for verification codes can allow someone else to access an account."
        },
        {
            keywords: ["password", "credential", "login"],
            explanation: "Requests for login credentials may be attempts to obtain private account access."
        },
        {
            keywords: ["urgent", "immediately", "pressure", "deadline"],
            explanation: "Pressure to act quickly can discourage careful verification."
        },
        {
            keywords: ["url", "link", "website", "domain"],
            explanation: "Unexpected links may lead to websites that imitate legitimate services."
        },
        {
            keywords: ["prize", "reward", "winner", "lottery"],
            explanation: "Unexpected rewards may be used to persuade recipients to share information or pay fees."
        },
        {
            keywords: ["bank", "payment", "money", "financial"],
            explanation: "Unexpected financial requests should be verified directly with the relevant organisation."
        },
        {
            keywords: ["suspension", "blocked", "locked", "account"],
            explanation: "Account-threat language may be used to create fear and encourage rushed decisions."
        },
        {
            keywords: ["personal information", "identity", "sensitive data"],
            explanation: "Requests for personal information should be checked against a trusted source."
        }
    ];

    for (const item of explanations) {
        if (item.keywords.some(keyword => text.includes(keyword))) {
            return item.explanation;
        }
    }

    return "This indicator was returned by the CyberAlert backend. Review it in the context of the complete message.";
}

function renderThreatExplanation(result, scannedMessage) {
    let modal = document.getElementById("threatExplanationModal");

    // Create modal once
    if (!modal) {
        modal = document.createElement("div");
        modal.id = "threatExplanationModal";

        modal.className =
            "fixed inset-0 z-[9999] hidden items-center justify-center bg-black/80 p-4 backdrop-blur-sm";

        modal.setAttribute("role", "dialog");
        modal.setAttribute("aria-modal", "true");
        modal.setAttribute("aria-labelledby", "threatExplanationHeading");

        modal.innerHTML = `
            <div class="w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-2xl border border-cyan-400/20 bg-[#0b1220] shadow-2xl">

                <div class="sticky top-0 z-10 flex items-center justify-between border-b border-white/10 bg-[#0b1220] p-5">
                    <div>
                        <p class="text-xs font-bold tracking-[2px] text-cyan-400">
                            CYBERALERT INTELLIGENCE
                        </p>
                        <h2 id="threatExplanationHeading"
                            class="mt-1 text-xl font-bold text-white">
                            Threat Explanation Report
                        </h2>
                    </div>

                    <button id="closeThreatExplanation"
                        type="button"
                        class="rounded-lg px-3 py-2 text-2xl text-slate-400 hover:bg-white/10 hover:text-white"
                        aria-label="Close modal">
                        ×
                    </button>
                </div>

                <div class="space-y-5 p-5">

                    <div class="rounded-xl border border-white/10 bg-white/[.03] p-4">
                        <p class="mb-2 text-xs font-semibold text-slate-400">
                            BACKEND DETECTION
                        </p>
                        <div class="flex flex-wrap items-center gap-3">
                            <span id="explanationRiskLevel"
                                class="rounded-full px-3 py-1 text-xs font-bold">
                            </span>
                            <span class="text-xs text-slate-500">
                                Based on the scanner response
                            </span>
                        </div>
                        <p id="explanationOverview"
                            class="mt-3 text-sm leading-6 text-slate-300"></p>
                    </div>

                    <div>
                        <h3 class="mb-3 font-semibold text-white">
                            Why was this message flagged?
                        </h3>
                        <div id="explanationIndicatorDetails"
                            class="space-y-3"></div>
                    </div>

                    <div>
                        <h3 class="mb-3 font-semibold text-white">
                            Message evidence
                        </h3>
                        <div id="explanationMessagePreview"
                            class="break-words rounded-xl border border-white/10 bg-[#111b2e] p-4 text-sm leading-6 text-slate-300">
                        </div>
                    </div>

                    <div>
                        <h3 class="mb-3 font-semibold text-white">
                            Recommended actions
                        </h3>
                        <div id="explanationActionList"
                            class="space-y-2"></div>
                    </div>

                    <p class="border-t border-white/10 pt-4 text-xs leading-5 text-slate-500">
                        This report explains the scanner's configured findings.
                        It is not a guarantee that a message is fraudulent or safe.
                    </p>
                </div>
            </div>
        `;

        document.body.appendChild(modal);

        modal.addEventListener("click", event => {
            if (event.target === modal) closeThreatExplanation();
        });

        document.getElementById("closeThreatExplanation")
            .addEventListener("click", closeThreatExplanation);

        document.addEventListener("keydown", event => {
            if (event.key === "Escape" && !modal.classList.contains("hidden")) {
                closeThreatExplanation();
            }
        });
    }

    // Read backend results
    const risk = String(result.risk_level || "Unknown");
    const indicators = Array.isArray(result.indicators)
        ? result.indicators
        : [];

    const urls = Array.isArray(result.urls_found)
        ? result.urls_found
        : [];

    const recommendations = Array.isArray(result.recommendations)
        ? result.recommendations
        : [
            "Verify the sender through an official communication channel.",
            "Do not share passwords, PINs or verification codes.",
            "Avoid unexpected links until their destination is verified.",
            "Do not make payments based only on an unexpected message."
        ];

    // Risk badge
    const riskElement = document.getElementById("explanationRiskLevel");
    const riskText = risk.toLowerCase();

    riskElement.textContent = risk.toUpperCase();

    riskElement.className =
        "rounded-full px-3 py-1 text-xs font-bold " +
        (riskText.includes("high")
            ? "border border-red-400/30 bg-red-400/10 text-red-300"
            : riskText.includes("medium") || riskText.includes("suspicious")
                ? "border border-amber-400/30 bg-amber-400/10 text-amber-300"
                : "border border-cyan-400/30 bg-cyan-400/10 text-cyan-300");

    // Overview
    document.getElementById("explanationOverview").textContent =
        `CyberAlert returned the risk level "${risk}". ` +
        `${indicators.length} indicator(s) were provided by the backend. ` +
        `Review the findings below before deciding how to respond.`;

    // Indicator explanations
    const details = document.getElementById("explanationIndicatorDetails");
    details.replaceChildren();

    if (indicators.length === 0 && urls.length === 0) {
        const empty = document.createElement("p");
        empty.className = "rounded-lg bg-white/[.03] p-3 text-sm text-slate-400";
        empty.textContent = "The backend did not return any specific indicators.";
        details.appendChild(empty);
    }

[
    ...indicators.map(item => {
        if (typeof item === "object" && item !== null) {
            return `${item.type}: ${item.detail} Evidence: ${item.evidence || ""}`;
        }
        return String(item);
    }),
    ...urls.map(url => `URL found: ${url}`)
]        .forEach((indicator, index) => {
            const card = document.createElement("div");
            card.className =
                "rounded-xl border border-white/10 bg-white/[.03] p-4";

            const title = document.createElement("p");
            title.className = "text-sm font-semibold text-cyan-300";
            title.textContent = `Finding ${index + 1}: ${String(indicator)}`;

            const explanation = document.createElement("p");
            explanation.className = "mt-2 text-sm leading-6 text-slate-400";
            explanation.textContent = getIndicatorExplanation(indicator);

            card.append(title, explanation);
            details.appendChild(card);
        });

    // Message preview
    document.getElementById("explanationMessagePreview").textContent =
        scannedMessage || "Message preview unavailable.";

    // Recommendations
    const actionList = document.getElementById("explanationActionList");
    actionList.replaceChildren();

    recommendations.forEach((recommendation, index) => {
        const item = document.createElement("div");
        item.className =
            "flex gap-3 rounded-lg border border-white/10 bg-white/[.03] p-3";

        const number = document.createElement("span");
        number.className = "font-bold text-cyan-400";
        number.textContent = String(index + 1).padStart(2, "0");

        const text = document.createElement("p");
        text.className = "text-sm leading-6 text-slate-300";
        text.textContent = String(recommendation);

        item.append(number, text);
        actionList.appendChild(item);
    });

    // Open modal
    modal.classList.remove("hidden");
    modal.classList.add("flex");
}

function closeThreatExplanation() {
    const modal = document.getElementById("threatExplanationModal");

    if (modal) {
        modal.classList.add("hidden");
        modal.classList.remove("flex");
    }
}

    // Check required HTML IDs
    if (
        !messageInput || !charCount || !sampleBtn || !clearBtn ||
        !analyzeBtn || !riskIcon || !analysisResult || !riskTitle ||
        !riskDescription || !indicatorList || !recommendationList
    ) {
        console.error("Message Scanner: Required HTML IDs are missing.");
        // return;
    }

    // Dark SweetAlert theme
    function cyberAlert(title, text, icon = "info") {
        if (typeof Swal !== "undefined") {
            return Swal.fire({
                title,
                text,
                icon,
                background: "#111827",
                color: "#f9fafb",
                confirmButtonColor: "#6366f1",
                customClass: {
                    popup: "cyberalert-swal"
                }
            });
        }

        // Fallback if SweetAlert2 is not loaded
        if (typeof showNotification === "function") {
            showNotification(text, icon === "error" ? "error" : "info");
        } else {
            alert(`${title}\n${text}`);
        }

        return Promise.resolve();
    }

    // Character counter
    function updateCounter() {
        charCount.textContent =
            `${messageInput.value.length} / ${MAX_LENGTH} characters`;

        charCount.style.color =
            messageInput.value.length > MAX_LENGTH
                ? "#ef4444"
                : "";
    }

    // Hide previous results
    function hideResults() {
        analysisResult.hidden = true;
    }

    // Add indicator
    function addIndicator(text) {
        const tag = document.createElement("span");
        tag.className = "word-tag";
        tag.textContent = text;
        indicatorList.appendChild(tag);
    }

    // Add recommendation
    function addRecommendation(text) {
        const item = document.createElement("div");
        item.className = "recommendation-item";
        item.textContent = text;
        recommendationList.appendChild(item);
    }

    // Clear old result content
    function clearResultContent() {
        indicatorList.replaceChildren();
        recommendationList.replaceChildren();
    }

    // Load sample message
    sampleBtn.addEventListener("click", async () => {
        messageInput.value =
            "URGENT! Your bank account will be suspended. Send your OTP and password immediately to verify your account. You have also won a cash prize. Claim it here: https://example.com";

        updateCounter();
        hideResults();

        await cyberAlert(
            "Sample Message Loaded",
            "You can now analyze this sample message.",
            "info"
        );
    });

    // Clear message
    clearBtn.addEventListener("click", async () => {
        messageInput.value = "";
        updateCounter();
        hideResults();
        clearResultContent();

        await cyberAlert(
            "Message Cleared",
            "The message input and previous results have been cleared.",
            "success"
        );

        messageInput.focus();
    });

    // Input changes
    messageInput.addEventListener("input", () => {
        updateCounter();
        hideResults();
    });

    // Map backend risk level to display settings
    function getRiskDisplay(risk) {
        const value = String(risk || "").toLowerCase();

        if (value.includes("high")) {
            return {
                symbol: "⚠",
                title: "High Risk Indicators",
                description:
                    "Multiple warning signs were detected. Do not follow the message's instructions without independent verification."
            };
        }

        if (value.includes("medium") || value.includes("suspicious")) {
            return {
                symbol: "!",
                title: "Suspicious Indicators",
                description:
                    "Warning signs were detected. Verify the sender through an official channel."
            };
        }

        if (value.includes("low")) {
            return {
                symbol: "¡",
                title: "Needs Review",
                description:
                    "Some warning signs may be present. Review the message carefully."
            };
        }

        if (
            value.includes("no obvious") ||
            value.includes("safe") ||
            value.includes("low risk")
        ) {
            return {
                symbol: "✔",
                title: "No Obvious Indicators",
                description:
                    "No configured warning patterns were detected. This does not prove the message is safe."
            };
        }

        return {
            symbol: "!",
            title: "Analysis Completed",
            description:
                "The scanner completed its analysis. Review the indicators below."
        };
    }

    // Recommendations
    function displayRecommendations() {
        const recommendations = [
            "Never share passwords, PINs or OTPs.",
            "Verify unexpected messages through official channels.",
            "Avoid opening unknown or unexpected links.",
            "Do not send money based only on a message."
        ];

        recommendations.forEach(addRecommendation);
    }

    // Display backend results
    function displayResults(result) {
        const display = getRiskDisplay(result.risk_level);

        const reputation = result.url_reputation;

if (reputation) {
    addIndicator(
        `URL Reputation: ${reputation.message || reputation.status}`
    );
}

        riskIcon.textContent = display.symbol;
        riskTitle.textContent = display.title;
        riskDescription.textContent = display.description;

        clearResultContent();

        const indicators = Array.isArray(result.indicators)
            ? result.indicators
            : [];

        if (indicators.length === 0) {
            addIndicator("No configured indicators detected.");
        } else {
indicators.forEach(indicator => {
    if (typeof indicator === "object" && indicator !== null) {
        const severity = String(indicator.severity || "info").toUpperCase();

        addIndicator(
            `${severity}: ${indicator.detail || indicator.type || "Indicator detected"}`
        );
    } else {
        addIndicator(String(indicator));
    }
});
        }

        // Display URLs found, if provided by backend
        const urls = Array.isArray(result.urls_found)
            ? result.urls_found
            : [];

        urls.forEach(url => {
            addIndicator(`URL found: ${url}`);
        });

displayRecommendations();

// Add the explanation button
let explainBtn = document.getElementById("explainThreatBtn");

if (!explainBtn) {
    explainBtn = document.createElement("button");
    explainBtn.id = "explainThreatBtn";
    explainBtn.type = "button";

    explainBtn.className =
        "mt-5 w-full rounded-xl border border-cyan-400/30 " +
        "bg-cyan-400/10 px-5 py-3 font-semibold text-cyan-300 " +
        "transition hover:bg-cyan-400/20";

    explainBtn.textContent = "✦ Explain Why This Message Was Flagged";
    analysisResult.appendChild(explainBtn);
}

explainBtn.onclick = () => {
    renderThreatExplanation(result, messageInput.value.trim());
};

analysisResult.hidden = false;

        // Scroll to result card
        const riskCard = document.getElementById("riskCard");

        if (riskCard) {
            riskCard.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        } else {
            analysisResult.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        }
    }

    
    // Analyze message using Flask backend
analyzeBtn.addEventListener("click", async (event) => {

     event.preventDefault();
    event.stopPropagation();

    // console.log("ANALYZE BUTTON CLICKED");
    // console.log("Current URL:", window.location.href);

    setTimeout(() => {
    // console.log("URL after click:", window.location.href);
}, 1000);

    const message = messageInput.value.trim();

        // Validation 1: Empty message
        if (!message) {
            await cyberAlert(
                "Message Required",
                "Please enter a message before starting the scan.",
                "warning"
            );
            messageInput.focus();
            return;
        }

        // Validation 2: Character limit
        if (message.length > MAX_LENGTH) {
            await cyberAlert(
                "Character Limit Exceeded",
                `Your message must not exceed ${MAX_LENGTH} characters.`,
                "error"
            );
            return;
        }

        // Validation 3: Reject control characters
        if (/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/.test(message)) {
            await cyberAlert(
                "Invalid Message",
                "Your message contains unsupported characters.",
                "error"
            );
            return;
        }

        // Prevent repeated clicks
        if (analyzeBtn.disabled) return;

        const originalButtonText = analyzeBtn.textContent;

        analyzeBtn.disabled = true;
        analyzeBtn.textContent = "Analyzing...";

        try {
            const response = await fetch(API_URL, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    message: message
                })
            });

            const data = await response.json().catch(() => ({}));

            // Backend validation or server error
            if (!response.ok) {
                throw new Error(
                    data.error || data.message ||
                    `Server returned error ${response.status}.`
                );
            }

            // Support both {result: {...}} and direct result responses
            const result = data.result || data;

            if (!result || !result.risk_level) {
                throw new Error("The server returned an unexpected response.");
            }

            displayResults(result);

            await cyberAlert(
                "Analysis Completed",
                "CyberAlert has finished analyzing your message.",
                "success"
            );

        } catch (error) {
            console.error("Message Scanner Error:", error);

            await cyberAlert(
                "Scanner Connection Error",
                error.message.includes("Failed to fetch")
                    ? "Cannot connect to CyberAlert's backend. Make sure Flask is running on port 5000."
                    : error.message,
                "error"
            );

        } finally {
            analyzeBtn.disabled = false;
            analyzeBtn.textContent = originalButtonText;
        }
    });

    // Initial setup
    updateCounter();
    hideResults();
});
