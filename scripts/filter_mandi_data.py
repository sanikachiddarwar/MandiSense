from pathlib import Path
import re
import requests
import pandas as pd

# MandiSense: download 2023-2025 AGMARKNET-derived yearly Parquet files
# and filter Maharashtra records for Onion, Soybean and Wheat.

BASE_URL = (
    "https://huggingface.co/datasets/"
    "DHIVAKARNAIDUSUNKARI/mandi-india-daily-prices-2001-2026/"
    "resolve/main/data/mandi_daily_by_year/mandi_daily_{year}.parquet"
)

PROJECT_DIR = Path(__file__).resolve().parents[1]
SOURCE_DIR = PROJECT_DIR / "data" / "raw" / "source_parquet"
OUTPUT_DIR = PROJECT_DIR / "data" / "processed"

YEARS = [2023, 2024, 2025]
CROP_PATTERNS = {
    "Onion": r"^onion$",
    "Soybean": r"^soya?bean$",
    "Wheat": r"^wheat$",
}

def download_file(year):
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    path = SOURCE_DIR / f"mandi_daily_{year}.parquet"

    if path.exists() and path.stat().st_size > 100_000:
        print(f"Already downloaded: {path.name}")
        return path

    url = BASE_URL.format(year=year)
    print(f"\nDownloading {year} data...")
    response = requests.get(url, stream=True, timeout=(30, 300))
    response.raise_for_status()

    content_type = response.headers.get("content-type", "").lower()
    if "text/html" in content_type:
        raise RuntimeError(
            f"{year} download returned HTML instead of Parquet. "
            "Delete the incomplete file and try again."
        )

    temp_path = path.with_suffix(".parquet.part")
    total = 0
    with temp_path.open("wb") as f:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                f.write(chunk)
                total += len(chunk)

    if total < 100_000:
        temp_path.unlink(missing_ok=True)
        raise RuntimeError(f"{year} file is unexpectedly small ({total} bytes).")

    temp_path.replace(path)
    print(f"Saved {path.name} ({total / (1024 * 1024):.1f} MB)")
    return path

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    frames = []

    for year in YEARS:
        path = download_file(year)
        print(f"Reading {path.name}...")
        df = pd.read_parquet(path)

        required = {"State", "Commodity", "Arrival_Date"}
        missing = required.difference(df.columns)
        if missing:
            raise RuntimeError(
                f"Expected columns missing from {year} data: {sorted(missing)}. "
                f"Found columns: {list(df.columns)}"
            )

        state = df["State"].astype("string").str.strip().str.casefold()
        commodity = df["Commodity"].astype("string").str.strip()

        crop_mask = pd.Series(False, index=df.index)
        for pattern in CROP_PATTERNS.values():
            crop_mask |= commodity.str.casefold().str.match(pattern, na=False)

        filtered = df.loc[
            state.eq("maharashtra") & crop_mask
        ].copy()

        print(f"{year}: {len(filtered):,} Maharashtra records for target crops")
        frames.append(filtered)

    if not frames:
        raise RuntimeError("No yearly data was loaded.")

    combined = pd.concat(frames, ignore_index=True)
    combined["Arrival_Date"] = pd.to_datetime(
        combined["Arrival_Date"], errors="coerce"
    )
    combined = combined.dropna(subset=["Arrival_Date"])

    # Standardize crop labels for output while preserving all source columns.
    commodity_norm = combined["Commodity"].astype("string").str.strip().str.casefold()
    combined["Crop"] = "Other"
    combined.loc[commodity_norm.eq("onion"), "Crop"] = "Onion"
    combined.loc[commodity_norm.str.match(r"^soya?bean$", na=False), "Crop"] = "Soybean"
    combined.loc[commodity_norm.eq("wheat"), "Crop"] = "Wheat"

    combined = combined.drop_duplicates()
    combined = combined.sort_values(
        ["Crop", "Arrival_Date", "District", "Market"],
        na_position="last"
    )

    combined_path = OUTPUT_DIR / "maharashtra_mandi_2023_2025.csv"
    combined.to_csv(combined_path, index=False, encoding="utf-8-sig")
    print(f"\nSaved combined file: {combined_path}")

    for crop in ["Onion", "Soybean", "Wheat"]:
        crop_df = combined.loc[combined["Crop"].eq(crop)].copy()
        crop_path = OUTPUT_DIR / f"{crop.lower()}_maharashtra_2023_2025.csv"
        crop_df.to_csv(crop_path, index=False, encoding="utf-8-sig")
        print(
            f"Saved {crop_path.name}: {len(crop_df):,} rows; "
            f"{crop_df['Arrival_Date'].min()} to {crop_df['Arrival_Date'].max()}"
        )

    summary = (
        combined.groupby(["Crop"], dropna=False)
        .agg(
            records=("Crop", "size"),
            districts=("District", "nunique"),
            markets=("Market", "nunique"),
            first_date=("Arrival_Date", "min"),
            last_date=("Arrival_Date", "max"),
        )
        .reset_index()
    )
    summary_path = OUTPUT_DIR / "mandisense_data_summary.csv"
    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")

    print("\nDATA COLLECTION COMPLETE")
    print(summary.to_string(index=False))
    print(f"\nOutput folder: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
