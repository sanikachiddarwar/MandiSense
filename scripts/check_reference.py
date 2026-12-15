
import requests
from getpass import getpass

BASE_URL = "https://api.ceda.ashoka.edu.in/v1"
API_KEY = getpass("Enter your CEDA API key: ")

headers = {
    "Authorization": f"Bearer {API_KEY}"
}

response = requests.get(
    BASE_URL + "/agmarknet/geographies",
    headers=headers,
    timeout=60
)

response.raise_for_status()

data = response.json()["output"]["data"]

maharashtra = [
    row for row in data
    if row["census_state_name"].strip().lower() == "maharashtra"
]

print("\nMAHARASHTRA GEOGRAPHY DETAILS")
print("Number of districts:", len(maharashtra))

for row in maharashtra:
    print(
        row["census_state_id"],
        row["census_district_id"],
        row["census_district_name"]
    )
