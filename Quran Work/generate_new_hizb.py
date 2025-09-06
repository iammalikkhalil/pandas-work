import pandas as pd

# Input files
hibz_file = "hibz.csv"
quran_file = "quran.csv"
output_file = "newHizb.csv"

# Load CSVs
hibz_df = pd.read_csv(hibz_file)
quran_df = pd.read_csv(quran_file)

# Ensure integer types
hibz_df["index"] = hibz_df["index"].astype(int)
hibz_df["sura"] = hibz_df["sura"].astype(int)
hibz_df["aya"] = hibz_df["aya"].astype(int)

# Map start points to globalAyahId
starts = []
for _, row in hibz_df.iterrows():
    match = quran_df[(quran_df["surahId"] == row["sura"]) & (quran_df["indexInSurah"] == row["aya"])]
    if not match.empty:
        start_global_id = int(match["globalAyahId"].iloc[0])
        starts.append((row["index"], start_global_id))
    else:
        raise ValueError(f"No match for HizbQuarter {row['index']} sura {row['sura']} aya {row['aya']}")

# DataFrame of starts
hizb_starts = pd.DataFrame(starts, columns=["hizbQuarterId", "startGlobalAyahId"])

# Compute endGlobalAyahId
hizb_starts["endGlobalAyahId"] = (
    hizb_starts["startGlobalAyahId"].shift(-1).fillna(quran_df["globalAyahId"].max() + 1).astype(int) - 1
)

# Compute hizbNumber (1..60) and quarterNumberInHizb (1..4)
hizb_starts["hizbNumber"] = ((hizb_starts["hizbQuarterId"] - 1) // 4 + 1).astype(int)
hizb_starts["quarterNumberInHizb"] = ((hizb_starts["hizbQuarterId"] - 1) % 4 + 1).astype(int)

# Reorder columns
new_hizb = hizb_starts[[
    "hizbQuarterId", "hizbNumber", "quarterNumberInHizb", "startGlobalAyahId", "endGlobalAyahId"
]]

# Save to CSV
new_hizb.to_csv(output_file, index=False, encoding="utf-8-sig")

print(f"✅ Generated {output_file}")
