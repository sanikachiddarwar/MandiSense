import requests
import pandas as pd
from getpass import getpass

BASE_URL = "https://api.ceda.ashoka.edu.in/v1"
API_KEY = getpass("Enter your CEDA API key: ")
print("API key entered:", bool(API_KEY.strip()))

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

crops = {
    "Onion": 23,
    "Soyabean": 13,
    "Wheat": 1
}

all_markets = []

for crop_name, commodity_id in crops.items():

    print(f"\nChecking markets for {crop_name}...")

    payload = {
        "commodity_id": commodity_id,
        "state_id": 27,
        "district_id": 516,
        "indicator": "price"
    }

    response = requests.post(
        BASE_URL + "/agmarknet/markets",
        headers=headers,
        json=payload,
        timeout=180
    )

    print("Status:", response.status_code)
    print("API RESPONSE:", response.text[:2000])
    response.raise_for_status()

    result = response.json()
    records = result.get("output", {}).get("data", [])

    print("Markets found:", len(records))

    for market in records:
        market["crop"] = crop_name
        all_markets.append(market)

df = pd.DataFrame(all_markets)

df.to_csv(
    "data/raw/maharashtra_markets.csv",
    index=False
)

print("\nTotal market entries:", len(df))
print("Saved: data/raw/maharashtra_markets.csv")
if not df.empty:
    print(df.groupby("crop").size())
else:
    print("No market data found.")