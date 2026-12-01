
import phonenumbers
from phonenumbers import geocoder, carrier, number_type


def analyze_phone_number(phone):

    if not isinstance(phone, str) or not phone.strip():
        return {
            "status": "error",
            "message": "Please provide a phone number."
        }

    phone = phone.strip()

    if len(phone) > 30:
        return {
            "status": "error",
            "message": "Phone number input is too long."
        }

    try:
        # Parse number using Pakistan as the default region.
        # International numbers beginning with + use their country code.
        parsed_number = phonenumbers.parse(phone, "PK")

        if not phonenumbers.is_possible_number(parsed_number):
            return {
                "status": "error",
                "message": "This phone number has an invalid length or format."
            }

        if not phonenumbers.is_valid_number(parsed_number):
            return {
                "status": "error",
                "message": "This phone number does not match valid numbering rules."
            }

        country_code = parsed_number.country_code
        national_number = parsed_number.national_number

        country = geocoder.description_for_number(
            parsed_number,
            "en"
        )

        network = carrier.name_for_number(
            parsed_number,
            "en"
        )

        number_format = phonenumbers.format_number(
            parsed_number,
            phonenumbers.PhoneNumberFormat.INTERNATIONAL
        )

        number_kind = number_type(parsed_number)

        number_types = {
            0: "Fixed line",
            1: "Mobile",
            2: "Fixed line or mobile",
            3: "Toll free",
            4: "Premium rate",
            5: "Shared cost",
            6: "VoIP",
            7: "Personal number",
            8: "Pager",
            9: "UAN",
            10: "Voicemail",
            99: "Unknown"
        }

        return {
            "status": "success",
            "valid": True,
            "country": country or "Unknown",
            "country_code": f"+{country_code}",
            "formatted_number": number_format,
            "number_type": number_types.get(number_kind, "Unknown"),
            "network": network or "Not available",
            "spam_check": "Not connected",
            "analysis_type": "Offline numbering validation",
            "warning": (
                "This result validates number format only. "
                "It does not identify the owner or confirm spam activity."
            )
        }

    except phonenumbers.NumberParseException:
        return {
            "status": "error",
            "message": "Unable to understand this phone number."
        }
