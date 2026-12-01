import requests

url = "http://127.0.0.1:5000/api/history"

response = requests.get(url)

print("Status Code:", response.status_code)
print("Scan History API Response:")

data = response.json()

print("Total Scans:", data.get("total_scans"))

for scan in data.get("history", []):
    print("------------------------------")
    print("Scan ID:", scan["scan_id"])
    print("Type:", scan["scan_type"])
    print("Risk:", scan["risk_level"])
    print("Date:", scan["created_at"])