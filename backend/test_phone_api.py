import requests

url = "http://127.0.0.1:5000/api/scan/phone"

test_data = {
    "phone": "03001234567"
}

response = requests.post(url, json=test_data)

print("Status Code:", response.status_code)
print("Phone Checker API Response:")
print(response.json())