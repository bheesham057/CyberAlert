
import requests

url = "http://127.0.0.1:5000/api/scan/website"

test_urls = [
    "https://google.com",
    "http://example.com",
    "www.gooogle.com",
    "not a valid url"
]

for website in test_urls:
    print("\nTesting:", website)

    response = requests.post(
        url,
        json={"url": website}
    )

    print("Status Code:", response.status_code)
    print("API Response:")
    print(response.json())
