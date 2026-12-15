
import requests
import pandas as pd
from getpass import getpass

# CEDA API configuration
BASE_URL = "https://api.ceda.ashoka.edu.in/v1"
API_KEY = getpass("Enter your CEDA API key: ")

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

# Test data: Onion, Maharashtra, Nashik, Lasalgaon
payload = {
    "commodity_id": 23,
    "state_id": 27,
    "district_id": [516],
    "market_id": [2484],
    "from_date": "2025-01-01",
    "to_date": "2025-01-31"
}

endpoints = {
    "prices": "/agmarknet/prices",
    "arrivals": "/agmarknet/quantities"
}

for name, endpoint in endpoints.items():

    print(f"\nDownloading {name}...")

    try:
        response = requests.post(
            BASE_URL + endpoint,
            headers=headers,
            json=payload,
            timeout=60
        )

        print("Status code:", response.status_code)
        response.raise_for_status()

        result = response.json()
        records = result.get("output", {}).get("data", [])

        if records:
            df = pd.DataFrame(records)
            filename = f"test_{name}.csv"
            df.to_csv(filename, index=False)

            print("Records downloaded:", len(df))
            print("Saved:", filename)
            print(df.head())
        else:
            print("No records returned:", result)

    except requests.exceptions.RequestException as e:
        print("API request failed:", e)

print("\nAPI testing completed.")
