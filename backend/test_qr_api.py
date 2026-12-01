
import requests

url = "http://127.0.0.1:5000/api/scan/qr"

test_data = {
    "content": "URGENT! Verify your account and send OTP to claim your free gift: http://example.com"
}

response = requests.post(url, json=test_data)

print("Status Code:", response.status_code)
print("QR Scanner API Response:")
print(response.json())
