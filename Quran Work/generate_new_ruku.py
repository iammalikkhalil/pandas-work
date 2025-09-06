import pandas as pd

# Input files
ruku_file = "ruku.csv"
quran_file = "quran.csv"
output_file = "newRuku.csv"

# Load CSVs
ruku_df = pd.read_csv(ruku_file)
quran_df = pd.read_csv(quran_file)

# Ensure integer types
ruku_df["index"] = ruku_df["index"].astype(int)
ruku_df["sura"] = ruku_df["sura"].astype(int)
ruku_df["aya"] = ruku_df["aya"].astype(int)

# Map start points to globalAyahId
starts = []
for _, row in ruku_df.iterrows():
    match = quran_df[(quran_df["surahId"] == row["sura"]) & (quran_df["indexInSurah"] == row["aya"])]
    if not match.empty:
        start_global_id = int(match["globalAyahId"].iloc[0])
        starts.append((row["index"], row["sura"], start_global_id))
    else:
        raise ValueError(f"No match for Ruku {row['index']} sura {row['sura']} aya {row['aya']}")

# DataFrame of starts
ruku_starts = pd.DataFrame(starts, columns=["rukuId", "surahId", "startGlobalAyahId"])

# Compute endGlobalAyahId
ruku_starts["endGlobalAyahId"] = (
    ruku_starts["startGlobalAyahId"].shift(-1).fillna(quran_df["globalAyahId"].max() + 1).astype(int) - 1
)

# Compute rukuNumberInSurah (reset per surah)
ruku_starts["rukuNumberInSurah"] = ruku_starts.groupby("surahId").cumcount() + 1

# Reorder columns
new_ruku = ruku_starts[[
    "rukuId", "surahId", "rukuNumberInSurah", "startGlobalAyahId", "endGlobalAyahId"
]]

# Save to CSV
new_ruku.to_csv(output_file, index=False, encoding="utf-8-sig")

print(f"✅ Generated {output_file}")
