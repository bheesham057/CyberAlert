import requests

url = "http://127.0.0.1:5000/api/dashboard/stats"

response = requests.get(url)

print("Status Code:", response.status_code)
print("\nDashboard Statistics:")

data = response.json()

print("Total Scans:", data.get("total_scans"))

print("\nScanner Statistics:")
for scanner, count in data.get("scanner_stats", {}).items():
    print(f"{scanner}: {count}")

print("\nRisk Statistics:")
for risk, count in data.get("risk_stats", {}).items():
    print(f"{risk}: {count}")

print("\nLatest Scan:")
print(data.get("latest_scan"))