
document.addEventListener("DOMContentLoaded", () => {

    // CyberAlert - Phone Checker
    // Stage 2: Flask API + SQLite Integration

    // ==========================================
    // HTML ELEMENTS
    // ==========================================

    const phoneInput = document.getElementById("phoneNumber");
    const checkButton = document.getElementById("checkPhoneBtn");
    const demoButton = document.getElementById("demoPhoneBtn");

    const progressPercent = document.getElementById("phoneProgressPercent");
    const progressFill = document.getElementById("phoneProgressFill");
    const progressMessage = document.getElementById("phoneProgressMessage");

    const formatResult = document.getElementById("phoneFormatResult");
    const countryResult = document.getElementById("phoneCountryResult");
    const typeResult = document.getElementById("phoneTypeResult");
    const databaseResult = document.getElementById("phoneDatabaseResult");

    const spamStatus = document.getElementById("spamStatus");
    const spamReportCount = document.getElementById("spamReportCount");
    const spamReportSource = document.getElementById("spamReportSource");
    const spamLastUpdated = document.getElementById("spamLastUpdated");

    const riskSymbol = document.getElementById("phoneRiskSymbol");
    const riskTitle = document.getElementById("phoneRiskTitle");
    const riskDescription = document.getElementById("phoneRiskDescription");
    const riskBadge = document.getElementById("phoneRiskBadge");

    const formatDetail = document.getElementById("phoneFormatDetail");
    const countryDetail = document.getElementById("phoneCountryDetail");
    const spamDetail = document.getElementById("phoneSpamDetail");

    const requiredElements = [
        phoneInput, checkButton, demoButton,
        progressPercent, progressFill, progressMessage,
        formatResult, countryResult, typeResult, databaseResult,
        spamStatus, spamReportCount, spamReportSource, spamLastUpdated,
        riskSymbol, riskTitle, riskDescription, riskBadge,
        formatDetail, countryDetail, spamDetail
    ];

    if (requiredElements.some(element => !element)) {
        console.error("Phone Checker: Some required HTML IDs are missing.");
        return;
    }

    // ==========================================
    // API CONFIGURATION
    // ==========================================

    const API_URL = "/api/scan/phone";

    // ==========================================
    // ALERT SYSTEM
    // ==========================================

    function showAlert(title, message, icon = "info") {

        if (typeof Swal !== "undefined") {
            return Swal.fire({
                title,
                text: message,
                icon,
                confirmButtonText: "Okay",
                background: "#111827",
                color: "#ffffff",
                confirmButtonColor: "#2563eb"
            });
        }

        alert(`${title}\n${message}`);
        return Promise.resolve();
    }

    // ==========================================
    // PROGRESS SYSTEM
    // ==========================================

    function setProgress(value, message) {

        progressPercent.textContent = `${value}%`;
        progressFill.style.width = `${value}%`;

        const dot = document.createElement("span");
        dot.className = "ph-status-dot";

        progressMessage.replaceChildren(
            dot,
            document.createTextNode(message)
        );
    }

    // ==========================================
    // COUNTRY NAME
    // ==========================================

    function getCountryName(countryCode) {

        if (!countryCode) return "Not identified";

        try {
            return new Intl.DisplayNames(["en"], {
                type: "region"
            }).of(countryCode);
        } catch {
            return countryCode;
        }
    }

    // ==========================================
    // SPAM STATUS
    // ==========================================

    function setSpamUnavailable() {

        spamStatus.textContent = "NOT CONNECTED";
        spamReportCount.textContent = "Not available";
        spamReportSource.textContent = "Not connected";
        spamLastUpdated.textContent = "Not available";

        databaseResult.textContent = "Not connected";
        spamDetail.textContent = "No reputation data available";
    }

    // ==========================================
    // RESET REPORT
    // ==========================================

    function resetReport() {

        formatResult.textContent = "Not Checked";
        countryResult.textContent = "Not Detected";
        typeResult.textContent = "Not Available";

        riskSymbol.textContent = "?";
        riskTitle.textContent = "Unknown Reputation";

        riskDescription.textContent =
            "Enter a phone number to analyze its format and available metadata.";

        riskBadge.textContent = "UNVERIFIED";

        formatDetail.textContent = "Not checked";
        countryDetail.textContent = "Not checked";

        setSpamUnavailable();

        setProgress(0, "Waiting for a phone number...");
    }

    // ==========================================
    // LOCAL VALIDATION
    // ==========================================

    function validatePhoneNumber(rawNumber) {

        const cleaned = rawNumber.trim();

        if (!cleaned) {
            return {
                valid: false,
                message: "Please enter a phone number."
            };
        }

        if (!/^[+\d\s().-]+$/.test(cleaned)) {
            return {
                valid: false,
                message: "Use digits, spaces, +, brackets, dots or hyphens only."
            };
        }

        const digits = cleaned.replace(/\D/g, "");

        if (digits.length < 7 || digits.length > 15) {
            return {
                valid: false,
                message: "The number must contain between 7 and 15 digits."
            };
        }

        if (typeof libphonenumber === "undefined") {
            return {
                unavailable: true,
                message: "The phone validation library could not load."
            };
        }

        try {

            const parsePhone =
                libphonenumber.parsePhoneNumberFromString;

            const parsed = parsePhone(
                cleaned,
                cleaned.startsWith("+") ? undefined : "PK"
            );

            if (!parsed || !parsed.isPossible() || !parsed.isValid()) {
                return {
                    valid: false,
                    message: "This number does not match a recognized numbering pattern."
                };
            }

            return {
                valid: true,
                parsed
            };

        } catch {

            return {
                valid: false,
                message: "Unable to validate this phone number."
            };
        }
    }

    // ==========================================
    // BACKEND API
    // ==========================================

    async function analyzePhoneWithBackend(phone) {

        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            body: JSON.stringify({
                phone: phone
            })
        });

        const responseText = await response.text();

            // console.log("Phone API HTTP Status:", response.status);
            // console.log("Phone API Raw Response:", responseText);

        let data;

        try {
            data = JSON.parse(responseText);
        } catch {
            throw new Error(
                `Backend returned invalid data (HTTP ${response.status}).`
            );
        }

        if (!response.ok || data.status === "error") {
            throw new Error(
                data.message || "Phone number analysis failed."
            );
        }

        return data;
    }

    // ==========================================
    // DISPLAY BACKEND RESULTS
    // ==========================================

    function displayPhoneResults(result) {

        const country = result.country || "Not identified";
        const countryCode = result.country_code || "";
        const formatted = result.formatted_number || "";
        const numberType = result.number_type || "Not identified";
        const network = result.network || "Not available";

        formatResult.textContent = "Valid Format ✓";

        countryResult.textContent = countryCode
            ? `${country} (${countryCode})`
            : country;

        typeResult.textContent = numberType;

        formatDetail.textContent = formatted || "Valid format";

        countryDetail.textContent = countryCode
            ? `${country} (${countryCode})`
            : country;

        // Display network metadata if available.
        databaseResult.textContent = network;

        // Spam reputation is not connected yet.
        setSpamUnavailable();

        riskSymbol.textContent = "?";
        riskTitle.textContent = "Reputation Not Verified";

        riskDescription.textContent =
            "The phone number has a recognized format. Network metadata may be available, but spam reputation and ownership have not been verified.";

        riskBadge.textContent = "NOT ASSESSED";

        setProgress(100, "Phone number analysis completed.");
    }

    // ==========================================
    // MAIN PHONE CHECK
    // ==========================================

    async function checkPhoneNumber() {

        const rawNumber = phoneInput.value.trim();

        resetReport();

        if (!rawNumber) {

            await showAlert(
                "Number Required",
                "Please enter a phone number first.",
                "warning"
            );

            phoneInput.focus();
            return;
        }

        checkButton.disabled = true;
        demoButton.disabled = true;

        try {

            // Step 1: Local validation
            setProgress(20, "Checking phone number format...");

            const validation = validatePhoneNumber(rawNumber);

            if (validation.unavailable) {
                throw new Error(validation.message);
            }

            if (!validation.valid) {

                formatResult.textContent = "Invalid Format";

                riskSymbol.textContent = "!";
                riskTitle.textContent = "Invalid Phone Number";

                riskDescription.textContent =
                    "The entered number did not pass format validation.";

                riskBadge.textContent = "INVALID FORMAT";

                formatDetail.textContent = "Invalid";
                countryDetail.textContent = "Not identified";

                setProgress(100, "Number format not recognized.");

                await showAlert(
                    "Invalid Phone Number",
                    validation.message,
                    "warning"
                );

                return;
            }

            // Step 2: Backend request
            setProgress(45, "Connecting to CyberAlert backend...");

            const parsed = validation.parsed;

            // Send normalized international number.
            const normalizedNumber = parsed.number;

            setProgress(65, "Analyzing phone number metadata...");

            const result = await analyzePhoneWithBackend(
                normalizedNumber
            );

            // Step 3: Display backend results
            if (!result.valid) {
                throw new Error(
                    result.message || "Backend could not validate this number."
                );
            }

            setProgress(85, "Preparing security report...");

            displayPhoneResults(result);

            // console.log("CyberAlert Phone Report:", {
            //     country: result.country,
            //     countryCode: result.country_code,
            //     formattedNumber: result.formatted_number,
            //     numberType: result.number_type,
            //     network: result.network,
            //     spamCheck: result.spam_check,
            //     scanId: result.scan_id || null
            // });

            await showAlert(
                "Phone Analysis Completed",
                `Recognized number: ${result.formatted_number || normalizedNumber}. Reputation and ownership have not been verified.`,
                "success"
            );

        } catch (error) {

            console.error("Phone Checker API Error:", error);

            setProgress(0, "Phone analysis failed.");

            riskSymbol.textContent = "!";
            riskTitle.textContent = "Analysis Failed";

            riskDescription.textContent = error.message;

            riskBadge.textContent = "ERROR";

            await showAlert(
                "Phone Checker Error",
                error.message || "Unable to connect to CyberAlert backend.",
                "error"
            );

        } finally {

            checkButton.disabled = false;
            demoButton.disabled = false;
        }
    }

    // ==========================================
    // DEMO MODE
    // ==========================================

    async function showDemo() {

        phoneInput.value = "+1 202 555 0123";

        resetReport();

        riskSymbol.textContent = "ⓘ";
        riskTitle.textContent = "Sample Demonstration";

        riskDescription.textContent =
            "This is a fictional example for testing the interface. No live reputation check was performed.";

        riskBadge.textContent = "DEMO ONLY";

        formatResult.textContent = "Demo Number";
        countryResult.textContent = "United States";
        typeResult.textContent = "Sample";

        formatDetail.textContent = "Demo only";
        countryDetail.textContent = "United States (example)";

        setProgress(100, "Demo information loaded.");

        await showAlert(
            "Demo Loaded",
            "This is a fictional example. No backend scan was performed.",
            "info"
        );
    }

    // ==========================================
    // EVENT LISTENERS
    // ==========================================

    checkButton.addEventListener("click", checkPhoneNumber);

    demoButton.addEventListener("click", showDemo);

    phoneInput.addEventListener("input", resetReport);

    // ==========================================
    // INITIALIZATION
    // ==========================================

    resetReport();

    // console.log("CyberAlert Phone Checker initialized with Flask API.");

});
