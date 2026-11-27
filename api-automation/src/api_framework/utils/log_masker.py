SENSITIVE_KEYS = {
    "password",
    "authorization",
    "token",
    "access_token",
    "refresh_token",
    "api_key",
    "client_secret",
    "cardnumber",
    "cardexpire",
    "iban"
}


def mask_sensitive_data(data):

    if isinstance(data, dict):

        masked_data = {}

        for key, value in data.items():

            if key.lower() in SENSITIVE_KEYS:
                masked_data[key] = "******"

            else:
                masked_data[key] = mask_sensitive_data(value)

        return masked_data

    elif isinstance(data, list):

        return [
            mask_sensitive_data(item)
            for item in data
        ]

    else:
        return data