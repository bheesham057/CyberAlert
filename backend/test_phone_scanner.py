
from scanners.phone_scanner import analyze_phone_number


test_numbers = [
    "03001234567",
    "+923001234567",
    "+14155552671",
    "12345",
    "abcdefgh"
]


for number in test_numbers:
    print("\nTesting:", number)

    result = analyze_phone_number(number)

    print("Analysis Result:")
    print(result)

    print("-" * 60)
