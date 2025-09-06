import pandas as pd

# Input files
juzz_file = "juz.csv"
quran_file = "quran.csv"
output_file = "newJuz.csv"

# Load CSVs
juzz_df = pd.read_csv(juzz_file)
quran_df = pd.read_csv(quran_file)

# Ensure integer types
juzz_df["index"] = juzz_df["index"].astype(int)
juzz_df["sura"] = juzz_df["sura"].astype(int)
juzz_df["aya"] = juzz_df["aya"].astype(int)

# Get start global IDs
starts = []
for _, row in juzz_df.iterrows():
    match = quran_df[(quran_df["surahId"] == row["sura"]) & (quran_df["indexInSurah"] == row["aya"])]
    if not match.empty:
        start_global_id = int(match["globalAyahId"].iloc[0])
        starts.append((row["index"], start_global_id))
    else:
        raise ValueError(f"No match found for Juz {row['index']} sura {row['sura']} aya {row['aya']}")

# Convert to DataFrame
juz_starts = pd.DataFrame(starts, columns=["juzId", "startGlobalAyahId"])

# Compute endGlobalAyahId
juz_starts["endGlobalAyahId"] = (
    juz_starts["startGlobalAyahId"].shift(-1).fillna(quran_df["globalAyahId"].max() + 1).astype(int) - 1
)

# Save to CSV
juz_starts.to_csv(output_file, index=False, encoding="utf-8-sig")

print(f"✅ Generated {output_file}")