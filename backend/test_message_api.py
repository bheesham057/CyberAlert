
import requests

url = "http://127.0.0.1:5000/api/scan/message"

data = {
    "message": "URGENT! Verify your account immediately. Claim your free gift here: https://example.com"
}

response = requests.post(url, json=data)

print("Status Code:", response.status_code)
print("API Response:")
print(response.json())
