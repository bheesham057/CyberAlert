import requests

url = "http://127.0.0.1:5000/api/alerts"

response = requests.get(url)

print("Status Code:", response.status_code)

data = response.json()

print("\nTotal Alerts:", data.get("total_alerts"))

for alert in data.get("alerts", []):
    print("------------------------------")
    print("Alert ID:", alert["alert_id"])
    print("Type:", alert["alert_type"])
    print("Message:", alert["message"])
    print("Risk:", alert["risk_level"])
    print("Date:", alert["created_at"])