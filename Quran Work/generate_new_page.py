import pandas as pd

# Input files
page_file = "page.csv"
quran_file = "quran.csv"
output_file = "newPage.csv"

# Load CSVs
page_df = pd.read_csv(page_file)
quran_df = pd.read_csv(quran_file)

# Ensure integer types
page_df["index"] = page_df["index"].astype(int)
page_df["sura"] = page_df["sura"].astype(int)
page_df["aya"] = page_df["aya"].astype(int)

# Map start points to globalAyahId
starts = []
for _, row in page_df.iterrows():
    match = quran_df[(quran_df["surahId"] == row["sura"]) & (quran_df["indexInSurah"] == row["aya"])]
    if not match.empty:
        start_global_id = int(match["globalAyahId"].iloc[0])
        starts.append((row["index"], start_global_id))
    else:
        raise ValueError(f"No match for Page {row['index']} sura {row['sura']} aya {row['aya']}")

# DataFrame of starts
page_starts = pd.DataFrame(starts, columns=["pageNumber", "startGlobalAyahId"])

# Compute endGlobalAyahId
page_starts["endGlobalAyahId"] = (
    page_starts["startGlobalAyahId"].shift(-1).fillna(quran_df["globalAyahId"].max() + 1).astype(int) - 1
)

# Save to CSV
page_starts.to_csv(output_file, index=False, encoding="utf-8-sig")

print(f"✅ Generated {output_file}")
