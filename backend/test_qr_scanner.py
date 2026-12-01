
from scanners.qr_scanner import analyze_qr_content


test_cases = [
    "Hello! Welcome to CyberAlert.",

    "https://google.com",

    "http://example.com",

    "URGENT! Verify your account and send OTP to claim your free gift: http://example.com"
]


for content in test_cases:
    print("\nTesting QR Content:")
    print(content)

    result = analyze_qr_content(content)

    print("Analysis Result:")
    print(result)
    print("-" * 60)
