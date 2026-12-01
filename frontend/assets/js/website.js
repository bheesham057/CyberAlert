document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // 1. CONFIGURATION
    // ==========================================

    const API_URL = "/api/scan/website";

    // ==========================================
    // 2. HTML ELEMENTS
    // ==========================================

    const websiteUrl = document.getElementById("websiteUrl");
    const scanBtn = document.getElementById("scanWebsiteBtn");
    const demoBtn = document.getElementById("loadDemoBtn");

    const progressPercent = document.getElementById("progressPercent");
    const progressFill = document.getElementById("progressFill");
    const progressMessage = document.getElementById("progressMessage");

    const httpsCheck = document.getElementById("httpsCheck");
    const domainCheck = document.getElementById("domainCheck");
    const threatCheck = document.getElementById("threatCheck");
    const structureCheck = document.getElementById("structureCheck");

    const results = document.getElementById("websiteResults");

    const riskSymbol = document.getElementById("riskSymbol");
    const riskTitle = document.getElementById("riskTitle");
    const riskDescription = document.getElementById("riskDescription");
    const riskBadge = document.getElementById("riskBadge");

    const httpsResult = document.getElementById("httpsResult");
    const domainResult = document.getElementById("domainResult");
    const threatResult = document.getElementById("threatResult");
    const structureResult = document.getElementById("structureResult");


    // ==========================================
    // 3. CHECK REQUIRED ELEMENTS
    // ==========================================

    const requiredElements = [
        websiteUrl, scanBtn, demoBtn,
        progressPercent, progressFill, progressMessage,
        httpsCheck, domainCheck, threatCheck, structureCheck,
        results, riskSymbol, riskTitle, riskDescription,
        riskBadge, httpsResult, domainResult,
        threatResult, structureResult
    ];

    if (requiredElements.some(element => !element)) {
        console.error("Website Scanner: Required HTML IDs are missing.");
        return;
    }


    // ==========================================
    // 4. DARK SWEETALERT
    // ==========================================

    function showAlert(title, message, icon = "info") {

        if (typeof Swal !== "undefined") {

            return Swal.fire({
                title: title,
                text: message,
                icon: icon,

                background: "#111827",
                color: "#f9fafb",

                confirmButtonText: "Okay",
                confirmButtonColor: "#2563eb",

                customClass: {
                    popup: "cyberalert-swal-popup",
                    title: "cyberalert-swal-title",
                    confirmButton: "cyberalert-swal-button"
                },

                buttonsStyling: true,
                allowOutsideClick: false
            });

        }

        if (typeof showNotification === "function") {
            showNotification(message, icon);
        } else {
            alert(message);
        }
    }


    // ==========================================
    // 5. PROGRESS FUNCTION
    // ==========================================

    function setProgress(percent, message) {

        progressPercent.textContent = `${percent}%`;
        progressFill.style.width = `${percent}%`;
        progressMessage.textContent = message;
    }


    // ==========================================
    // 6. CHECK STATUS FUNCTION
    // ==========================================

    function updateCheck(element, state, message) {

        element.classList.remove(
            "status-good",
            "status-warning",
            "status-neutral"
        );

        if (state === "good") {

            element.textContent = `✓ ${message}`;
            element.classList.add("status-good");

        } else if (state === "warning") {

            element.textContent = `⚠ ${message}`;
            element.classList.add("status-warning");

        } else {

            element.textContent = `— ${message}`;
            element.classList.add("status-neutral");
        }
    }


    // ==========================================
    // 7. RESET SCANNER
    // ==========================================

    function resetScanner() {

        results.hidden = true;

        updateCheck(httpsCheck, "neutral", "Pending");
        updateCheck(domainCheck, "neutral", "Pending");
        updateCheck(threatCheck, "neutral", "Not connected");
        updateCheck(structureCheck, "neutral", "Pending");

        httpsResult.textContent = "Not checked";
        domainResult.textContent = "Not checked";
        threatResult.textContent = "Not connected";
        structureResult.textContent = "Not checked";

        riskSymbol.textContent = "?";
        riskTitle.textContent = "Needs Verification";
        riskDescription.textContent = "No analysis performed yet.";
        riskBadge.textContent = "UNVERIFIED";

        riskBadge.classList.remove(
            "status-good",
            "status-warning"
        );

        setProgress(0, "Waiting for a website URL...");
    }


    // ==========================================
    // 8. URL VALIDATION
    // ==========================================

    function validateWebsiteInput(input) {

        if (!input) {
            return {
                valid: false,
                message: "Please enter a website URL."
            };
        }

        if (/\s/.test(input)) {
            return {
                valid: false,
                message: "Website URL must not contain spaces."
            };
        }

        if (input.length > 2048) {
            return {
                valid: false,
                message: "Website URL is too long."
            };
        }

        const normalizedInput =
            /^[a-z][a-z0-9+.-]*:/i.test(input)
                ? input
                : `https://${input}`;

        let url;

        try {
            url = new URL(normalizedInput);
        } catch {
            return {
                valid: false,
                message: "Invalid URL. Example: https://example.com"
            };
        }

        if (!["http:", "https:"].includes(url.protocol)) {
            return {
                valid: false,
                message: "Only HTTP and HTTPS URLs are supported."
            };
        }

        const hostname = url.hostname;

        if (!hostname || !hostname.includes(".")) {
            return {
                valid: false,
                message: "Please enter a valid-looking domain."
            };
        }

        const labels = hostname.split(".");

        const invalidLabel = labels.some(label =>
            !label ||
            label.length > 63 ||
            !/^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$/i.test(label)
        );

        if (invalidLabel) {
            return {
                valid: false,
                message: "The domain has invalid formatting."
            };
        }

        return {
            valid: true,
            url: url
        };
    }


    // ==========================================
    // 9. DISPLAY BACKEND RESULTS
    // ==========================================

    function displayResults(data, parsedURL) {

        const riskLevel = String(
            data.risk_level || "Not assessed"
        ).toLowerCase();

        const indicators = Array.isArray(data.indicators)
            ? data.indicators
            : [];

        // HTTPS CHECK

        if (parsedURL.protocol === "https:") {

            updateCheck(httpsCheck, "good", "HTTPS detected");
            httpsResult.textContent = "✓ HTTPS detected";

        } else {

            updateCheck(httpsCheck, "warning", "HTTPS not detected");
            httpsResult.textContent = "⚠ HTTP - No HTTPS";
        }


        // DOMAIN CHECK

        const domainIssues = indicators.filter(item =>
            /domain|ip address|subdomain|lookalike|resemblance|punycode|hyphen/i.test(item)
        );

        if (domainIssues.length > 0) {

            updateCheck(domainCheck, "warning", "Warning indicators found");

            domainResult.textContent =
                `⚠ ${domainIssues.length} warning(s) found`;

        } else {

            updateCheck(domainCheck, "good", "No obvious indicators");

            domainResult.textContent = "✓ No obvious indicators";
        }


        // THREAT DATABASE CHECK

        updateCheck(threatCheck, "neutral", "Not connected");

        threatResult.textContent =
            "— Live threat database is not connected";


        // URL STRUCTURE CHECK

        const structureIssues = indicators.filter(item =>
            /URL|link|shortening|verification|login|password|port|long/i.test(item)
        );

        if (structureIssues.length > 0) {

            updateCheck(
                structureCheck,
                "warning",
                "Warning indicators found"
            );

            structureResult.textContent =
                `⚠ ${structureIssues.length} warning(s) found`;

        } else {

            updateCheck(
                structureCheck,
                "good",
                "No obvious indicators"
            );

            structureResult.textContent = "✓ No obvious indicators";
        }


        // RISK DISPLAY

        let title = "Needs Verification";
        let symbol = "!";
        let badge = "REVIEW";
        let description =
            "The website requires further verification.";

        if (riskLevel.includes("high")) {

            title = "High Risk Indicators";
            symbol = "⚠";
            badge = "HIGH RISK";

            description =
                "Multiple warning indicators were detected. Avoid entering personal information until the website is independently verified.";

        } else if (riskLevel.includes("medium")) {

            title = "Suspicious Indicators";
            symbol = "!";
            badge = "SUSPICIOUS";

            description =
                "Some warning indicators were detected. Review the website carefully.";

        } else if (
            riskLevel.includes("no obvious") ||
            riskLevel.includes("low")
        ) {

            title = "No Obvious URL Issues";
            symbol = "✓";
            badge = "NO OBVIOUS ISSUES";

            description =
                "No configured warning patterns were detected. This does not prove the website is safe.";
        }

        riskSymbol.textContent = symbol;
        riskTitle.textContent = title;
        riskBadge.textContent = badge;

        riskDescription.textContent =
            description +
            " Live threat database checking is not connected.";

        riskBadge.classList.remove(
            "status-good",
            "status-warning"
        );

        if (
            riskLevel.includes("no obvious") ||
            riskLevel.includes("low")
        ) {

            riskBadge.classList.add("status-good");

        } else {

            riskBadge.classList.add("status-warning");
        }

        results.hidden = false;

        return {
            title: title,
            description: description,
            riskLevel: riskLevel
        };
    }


    // ==========================================
    // 10. MAIN WEBSITE SCANNER
    // ==========================================

    async function scanWebsite() {

        const input = websiteUrl.value.trim();

        const validation = validateWebsiteInput(input);

        if (!validation.valid) {

            showAlert(
                "Invalid Website URL",
                validation.message,
                "error"
            );

            return;
        }

        const parsedURL = validation.url;

        websiteUrl.value = parsedURL.href;

        resetScanner();

        scanBtn.disabled = true;

        const originalButtonText = scanBtn.textContent;

        scanBtn.textContent = "Scanning...";

        try {

            setProgress(15, "Preparing website scan...");

            setProgress(35, "Connecting to CyberAlert backend...");

            const response = await fetch(API_URL, {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    url: parsedURL.href
                })
            });

            setProgress(65, "Analyzing website...");

            let responseData;

            try {
                responseData = await response.json();
            } catch {
                throw new Error("Backend returned an invalid response.");
            }

            if (!response.ok) {

                throw new Error(
                    responseData.message ||
                    responseData.error ||
                    `Server error: ${response.status}`
                );
            }

            if (responseData.status === "error") {

                throw new Error(
                    responseData.message || "Website scan failed."
                );
            }

            // Supports both {result: {...}} and direct result responses.
            const scanData = responseData.result || responseData;

            if (!scanData.risk_level) {
                throw new Error("Backend response is missing risk information.");
            }

            setProgress(85, "Preparing security report...");

            const report = displayResults(scanData, parsedURL);

            setProgress(100, "Website analysis completed.");

            // console.log("Website Scanner Report:", {
            //     url: parsedURL.href,
            //     result: scanData,
            //     scanId: responseData.scan_id || null
            // });

            // FINAL ALERT

            if (report.riskLevel.includes("high")) {

                await showAlert(
                    "High Risk Indicators!",
                    report.description,
                    "error"
                );

            } else if (report.riskLevel.includes("medium")) {

                await showAlert(
                    "Suspicious Website Indicators",
                    report.description,
                    "warning"
                );

            } else {

                await showAlert(
                    "Scan Completed!",
                    "No obvious URL issues were detected. This does not guarantee that the website is safe.",
                    "success"
                );
            }

        } catch (error) {

            console.error("Website Scanner Error:", error);

            setProgress(0, "Website scan failed.");

            showAlert(
                "Scan Error",
                error.message ||
                "Unable to connect to CyberAlert backend.",
                "error"
            );

        } finally {

            scanBtn.disabled = false;
            scanBtn.textContent = originalButtonText;
        }
    }


    // ==========================================
    // 11. BUTTON EVENTS
    // ==========================================

    scanBtn.type = "button";
    demoBtn.type = "button";

    scanBtn.addEventListener("click", (event) => {

        event.preventDefault();

        scanWebsite();
    });


    // DEMO BUTTON

    demoBtn.addEventListener("click", (event) => {

        event.preventDefault();

        websiteUrl.value =
            "http://example.com/login?verify=account";

        resetScanner();

        if (typeof showNotification === "function") {

            showNotification(
                "Demo URL loaded. Click Scan Website.",
                "info"
            );
        }
    });


    // RESET WHEN INPUT CHANGES

    websiteUrl.addEventListener("input", () => {

        resetScanner();
    });


    // ==========================================
    // 12. STARTUP
    // ==========================================

    resetScanner();

    // console.log("CyberAlert Website Scanner initialized.");

});