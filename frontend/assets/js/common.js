
// CyberAlert - Common Frontend Functions

// Display a notification
function showNotification(message, type = "info") {
    const notification = document.createElement("div");

    notification.className = `notification ${type}`;
    notification.textContent = message;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.remove();
    }, 3000);
}

// Clear an input field
function clearInput(elementId) {
    const element = document.getElementById(elementId);

    if (element) {
        element.value = "";
    }
}

// Display a loading state on a button
function setButtonLoading(button, loading, originalText = "Submit") {
    if (!button) return;

    button.disabled = loading;
    button.textContent = loading ? "Please wait..." : originalText;
}

// Format a date for display
function formatDate(date = new Date()) {
    return date.toLocaleString();
}

// console.log("HEllo World")