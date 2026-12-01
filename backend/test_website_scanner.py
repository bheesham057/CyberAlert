
from scanners.website_scanner import analyze_website

test_urls = [
    "https://google.com",
    "http://example.com",
    "www.gooogle.com",
    "not a valid url"
]

for url in test_urls:
    print("\nTesting:", url)

    result = analyze_website(url)

    print(result)
