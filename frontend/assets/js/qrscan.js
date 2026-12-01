
// CyberAlert - QR Code Scanner
// Stage 2: ZXing + Flask Backend Integration

document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // HTML ELEMENTS
    // ==========================================

    const qrImage = document.getElementById("qrImage");
    const selectImageBtn = document.getElementById("selectQrImageBtn");
    const startCameraBtn = document.getElementById("startQrCameraBtn");
    const cameraPreview = document.getElementById("qrCameraPreview");

    const contentType = document.getElementById("qrContentType");
    const contentDisplay = document.getElementById("qrContentDisplay");
    const scanStatus = document.getElementById("qrScanStatus");

    const urlEmpty = document.getElementById("qrUrlEmpty");
    const urlDemo = document.getElementById("qrUrlDemo");

    const requiredElements = [
        qrImage,
        selectImageBtn,
        startCameraBtn,
        cameraPreview,
        contentType,
        contentDisplay,
        scanStatus,
        urlEmpty,
        urlDemo
    ];

    if (requiredElements.some(element => !element)) {
        console.error("QR Scanner: Required HTML elements are missing.");
        return;
    }

    // ==========================================
    // VARIABLES
    // ==========================================

let cameraStream = null;
let cameraFrameId = null;
let scanning = false;
let scanInProgress = false;
let activeImageUrl = null;

    const API_URL = "http://127.0.0.1:5000/api/scan/qr";
    
    urlDemo.hidden = true;

    // ==========================================
    // ALERT SYSTEM
    // ==========================================

    function showAlert(title, message, icon = "info") {

        if (typeof Swal !== "undefined") {
            return Swal.fire({
                title,
                text: message,
                icon,
                background: "#111827",
                color: "#f9fafb",
                confirmButtonText: "Okay",
                confirmButtonColor: "#2563eb",
                customClass: {
                    popup: "cyberalert-swal-popup",
                    title: "cyberalert-swal-title",
                    confirmButton: "cyberalert-swal-button"
                },
                allowOutsideClick: false
            });
        }

        alert(`${title}\n${message}`);
        return Promise.resolve();
    }

    // ==========================================
    // CAMERA CONTROL
    // ==========================================

function stopCamera() {
    scanning = false;

    if (cameraFrameId !== null) {
        cancelAnimationFrame(cameraFrameId);
        cameraFrameId = null;
    }

    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
    }

    const video = cameraPreview.querySelector("video");

    if (video) {
        video.remove();
    }

    startCameraBtn.textContent = "Start Camera";
}

    // ==========================================
    // RESET RESULTS
    // ==========================================

    function resetResults() {

        contentType.textContent = "Not detected";
        scanStatus.textContent = "WAITING FOR SCAN";

        contentDisplay.replaceChildren();

        const icon = document.createElement("div");
        icon.className = "qr-empty-icon";
        icon.textContent = "▦";

        const heading = document.createElement("h3");
        heading.textContent = "No QR Content Yet";

        const paragraph = document.createElement("p");
        paragraph.textContent =
            "Upload an image or start your camera to scan a QR code.";

        contentDisplay.append(icon, heading, paragraph);

        urlEmpty.hidden = false;
        urlDemo.hidden = true;

        const oldResult = document.getElementById("qrUrlResult");

        if (oldResult) {
            oldResult.remove();
        }
    }

    // ==========================================
    // CONTENT TYPE
    // ==========================================

    function getContentType(value) {

        const text = value.trim();

        if (/^https?:\/\//i.test(text)) return "Website URL";
        if (/^WIFI:/i.test(text)) return "Wi-Fi Information";
        if (/^mailto:/i.test(text)) return "Email Address";
        if (/^tel:/i.test(text)) return "Phone Number";
        if (/^SMSTO:/i.test(text)) return "SMS Information";
        if (/^BEGIN:VCARD/i.test(text)) return "Contact Card";

        return "Plain Text";
    }

    // ==========================================
    // DISPLAY DECODED URL
    // ==========================================

    function displayUrlResult(value) {

        const oldResult = document.getElementById("qrUrlResult");

        if (oldResult) {
            oldResult.remove();
        }

        urlEmpty.hidden = true;

        const result = document.createElement("div");
        result.id = "qrUrlResult";
        result.className = "qr-url-demo";

        const linkInfo = document.createElement("div");
        linkInfo.className = "qr-demo-link";

        const icon = document.createElement("span");
        icon.textContent = "🌐";

        const details = document.createElement("div");

        const label = document.createElement("small");
        label.textContent = "DECODED URL · NOT VERIFIED";

        const urlText = document.createElement("strong");
        urlText.textContent = value;

        details.append(label, urlText);
        linkInfo.append(icon, details);

        const badge = document.createElement("span");
        badge.className = "qr-unverified-label";
        badge.textContent = "UNVERIFIED";

        result.append(linkInfo, badge);
        urlEmpty.after(result);
    }

    // ==========================================
    // DISPLAY SECURITY INDICATORS
    // ==========================================

    function displayIndicators(indicators) {

        if (!Array.isArray(indicators) || indicators.length === 0) {
            return;
        }

        const heading = document.createElement("h3");
        heading.textContent = "Security Indicators";

        const list = document.createElement("ul");

        indicators.forEach(item => {

            const li = document.createElement("li");
            li.textContent = String(item);

            list.appendChild(li);
        });

        contentDisplay.append(heading, list);
    }

    // ==========================================
    // BACKEND ANALYSIS
    // ==========================================


async function analyzeWithBackend(value) {

    const response = await fetch("/api/scan/qr", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Accept": "application/json"
        },
        body: JSON.stringify({
            content: value
        })
    });

    // Read the response as text first.
    const responseText = await response.text();

    // console.log("QR Backend HTTP Status:", response.status);
    // console.log("QR Backend Raw Response:", responseText);

    // Then try to parse JSON.
    let data;

    try {
        data = JSON.parse(responseText);
    } catch (error) {
        throw new Error(
            `Flask returned non-JSON data (HTTP ${response.status}). Check the VS Code terminal.`
        );
    }

    if (!response.ok || data.status === "error") {
        throw new Error(
            data.message ||
            data.error ||
            `QR analysis failed (HTTP ${response.status}).`
        );
    }

    return data.result || data;
}


    // ==========================================
    // MAIN DECODED CONTENT FUNCTION
    // ==========================================

    async function displayDecodedContent(decodedText) {

        const value = String(decodedText || "").trim();

        if (!value) {
            await showAlert(
                "Empty QR Code",
                "No readable content was found.",
                "warning"
            );
            return;
        }

        if (scanInProgress) return;

        scanInProgress = true;
        stopCamera();

        const type = getContentType(value);

        contentType.textContent = type;
        scanStatus.textContent = "ANALYZING CONTENT...";

        contentDisplay.replaceChildren();

        const heading = document.createElement("h3");
        heading.textContent = "QR Content Extracted";

        const output = document.createElement("p");
        output.className = "qr-decoded-text";
        output.textContent = value;
        output.style.whiteSpace = "pre-wrap";
        output.style.overflowWrap = "anywhere";

        contentDisplay.append(heading, output);

        const urlMatch = value.match(/https?:\/\/[^\s<>"']+/i);

        if (urlMatch) {
            displayUrlResult(urlMatch[0]);
        } else {
            urlEmpty.hidden = false;

            const oldResult = document.getElementById("qrUrlResult");

            if (oldResult) {
                oldResult.remove();
            }
        }

        try {

            const result = await analyzeWithBackend(value);

            const risk = String(
                result.risk_level || "Not assessed"
            );

            const normalizedRisk = risk.toLowerCase();

            const indicators = Array.isArray(result.indicators)
                ? result.indicators
                : [];

            scanStatus.textContent = "SCAN COMPLETED";

            displayIndicators(indicators);

            // console.log("CyberAlert QR Report:", {
            //     contentType: type,
            //     riskLevel: risk,
            //     indicators,
            //     scanId: result.scan_id || null
            // });

            if (normalizedRisk.includes("high")) {

                await showAlert(
                    "High Risk Indicators!",
                    "Multiple warning signs were detected. Avoid opening suspicious links or sharing personal information.",
                    "error"
                );

            } else if (normalizedRisk.includes("medium")) {

                await showAlert(
                    "Suspicious Indicators Found",
                    "Some warning signs were detected. Verify the content before trusting it.",
                    "warning"
                );

            } else if (
                normalizedRisk.includes("no obvious") ||
                normalizedRisk.includes("low")
            ) {

                await showAlert(
                    "QR Analysis Completed",
                    "No obvious warning patterns were detected. This does not guarantee that the content is safe.",
                    "success"
                );

            } else {

                await showAlert(
                    "Analysis Completed",
                    "The QR content was processed, but its risk level was not assessed.",
                    "info"
                );
            }

        } catch (error) {

            console.error("QR Backend Error:", error);

            scanStatus.textContent = "BACKEND ANALYSIS FAILED";

            await showAlert(
                "Backend Connection Error",
                error.message || "Unable to connect to CyberAlert.",
                "error"
            );

        } finally {
            scanInProgress = false;
        }
    }

    // ==========================================
    // ZXING DECODER
    // ==========================================
// ==========================================
// jsQR DECODER
// ==========================================

function decodeCanvas(canvas) {
    if (typeof jsQR !== "function") {
        throw new Error("jsQR library is not loaded. Check your internet connection.");
    }

    const context = canvas.getContext("2d", {
        willReadFrequently: true
    });

    const imageData = context.getImageData(
        0,
        0,
        canvas.width,
        canvas.height
    );

    return jsQR(
        imageData.data,
        imageData.width,
        imageData.height,
        {
            inversionAttempts: "attemptBoth"
        }
    );
}


// ==========================================
// IMAGE UPLOAD AND DECODING
// ==========================================

async function decodeImage(file) {
    if (!file) return;

    if (!file.type.startsWith("image/")) {
        await showAlert(
            "Unsupported File",
            "Please select a valid image file.",
            "error"
        );
        return;
    }

    stopCamera();

    if (scanInProgress) return;

    scanStatus.textContent = "READING QR IMAGE...";

    if (activeImageUrl) {
        URL.revokeObjectURL(activeImageUrl);
        activeImageUrl = null;
    }

    activeImageUrl = URL.createObjectURL(file);

    const image = new Image();

    image.onload = async () => {
        try {
            const canvas = document.createElement("canvas");

            const maxDimension = 2400;
            const scale = Math.min(
                3,
                maxDimension / Math.max(
                    image.naturalWidth,
                    image.naturalHeight
                )
            );

            canvas.width = Math.round(image.naturalWidth * scale);
            canvas.height = Math.round(image.naturalHeight * scale);

            const context = canvas.getContext("2d", {
                willReadFrequently: true
            });

            context.imageSmoothingEnabled = false;

            context.drawImage(
                image,
                0,
                0,
                canvas.width,
                canvas.height
            );

            const result = decodeCanvas(canvas);

            if (!result || !result.data) {
                throw new Error("No readable QR code was detected.");
            }

            // console.log("QR decoded successfully:", result.data);

            await displayDecodedContent(result.data);

        } catch (error) {
            console.error("QR Image Decoder Error:", error);

            scanStatus.textContent = "QR NOT DETECTED";

            await showAlert(
                "QR Not Detected",
                "Could not decode this QR image. Try a clearer image with the complete QR code visible.",
                "warning"
            );

        } finally {
            if (activeImageUrl) {
                URL.revokeObjectURL(activeImageUrl);
                activeImageUrl = null;
            }
        }
    };

    image.onerror = async () => {
        scanStatus.textContent = "IMAGE ERROR";

        await showAlert(
            "Image Error",
            "CyberAlert could not read this image.",
            "error"
        );

        if (activeImageUrl) {
            URL.revokeObjectURL(activeImageUrl);
            activeImageUrl = null;
        }
    };

    image.src = activeImageUrl;
}

    // ==========================================
    // IMAGE UPLOAD BUTTON
    // ==========================================

    selectImageBtn.addEventListener("click", () => {
        qrImage.click();
    });

    qrImage.addEventListener("change", () => {

        const file = qrImage.files[0];

        if (file) {
            decodeImage(file);
        }

        qrImage.value = "";
    });

    // ==========================================
    // LIVE CAMERA SCANNER
    // ==========================================

 // ==========================================
// LIVE CAMERA SCANNER
// ==========================================

async function startCamera() {
    if (scanning) return;

    try {
        if (typeof jsQR !== "function") {
            throw new Error("jsQR library is not loaded.");
        }

        cameraPreview.replaceChildren();

        const video = document.createElement("video");

        video.setAttribute("playsinline", "");
        video.autoplay = true;
        video.muted = true;

        cameraPreview.appendChild(video);

        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: "environment"
            },
            audio: false
        });

        video.srcObject = cameraStream;
        await video.play();

        scanning = true;
        startCameraBtn.textContent = "Stop Camera";

        const canvas = document.createElement("canvas");
        const context = canvas.getContext("2d", {
            willReadFrequently: true
        });

        function scanFrame() {
            if (!scanning || scanInProgress) return;

            if (video.readyState === video.HAVE_ENOUGH_DATA) {
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;

                context.drawImage(
                    video,
                    0,
                    0,
                    canvas.width,
                    canvas.height
                );

                try {
                    const result = decodeCanvas(canvas);

                    if (result && result.data) {
                        // console.log("Camera QR decoded:", result.data);

                        stopCamera();
                        displayDecodedContent(result.data);
                        return;
                    }
                } catch (error) {
                    console.warn("Camera decode attempt:", error);
                }
            }

            cameraFrameId = requestAnimationFrame(scanFrame);
        }

        scanFrame();

    } catch (error) {
        console.error("QR Camera Error:", error);

        stopCamera();

        const message = error.name === "NotAllowedError"
            ? "Camera permission was denied. Allow camera access in your browser."
            : error.message || "Could not start the camera.";

        await showAlert(
            "Camera Error",
            message,
            "error"
        );
    }
}

    // ==========================================
    // CAMERA BUTTON
    // ==========================================

    startCameraBtn.addEventListener("click", () => {

        if (scanning) {

            stopCamera();
            cameraPreview.textContent = "Camera stopped.";

        } else {

            startCamera();
        }
    });

    // ==========================================
    // PAGE CLEANUP
    // ==========================================

    window.addEventListener("beforeunload", () => {

        stopCamera();

        if (activeImageUrl) {
            URL.revokeObjectURL(activeImageUrl);
        }
    });

    // ==========================================
    // INITIALIZATION
    // ==========================================

    resetResults();

    // console.log("CyberAlert QR Scanner initialized with ZXing.");

});
