import pandas as pd

# Input files
surah_file = "surah.csv"
quran_file = "quran.csv"
output_file = "newSurah.csv"

# Predefined list of SurahId → Mukattaat
mukattaat_map = {
    2: "الم", 3: "الم", 7: "المص", 10: "الر", 11: "الر", 12: "الر", 13: "المر", 14: "الر",
    15: "الر", 19: "كهيعص", 20: "طه", 26: "طسم", 27: "طس", 28: "طسم", 29: "الم",
    30: "الم", 31: "الم", 32: "الم", 36: "يس", 38: "ص", 40: "حم", 41: "حم",
    42: "حم عسق", 43: "حم", 44: "حم", 45: "حم", 46: "حم", 50: "ق", 68: "ن"
}

def wrap(val: str) -> str:
    """Always wrap string fields in triple quotes"""
    if pd.isna(val) or val == "":
        return '""""""'
    return f'"""{val}"""'

# Load CSVs
surah_df = pd.read_csv(surah_file)
quran_df = pd.read_csv(quran_file)

# --- compute start and end global ayah ids per surah ---
ayah_ranges = quran_df.groupby("surahId")["globalAyahId"].agg(["min", "max"]).reset_index()
ayah_ranges = ayah_ranges.rename(columns={"min": "startGlobalAyahId", "max": "endGlobalAyahId"})

# Clean and map columns
new_surah = pd.DataFrame()
new_surah["surahId"] = surah_df["index"].astype(int)
new_surah["nameArabic"] = surah_df["name"].str.strip('"').apply(wrap)
new_surah["nameTransliteration"] = surah_df["tname"].str.strip('"').apply(wrap)
new_surah["nameEnglish"] = surah_df["ename"].str.strip('"').apply(wrap)
new_surah["ayahCount"] = surah_df["ayas"].astype(int)
new_surah["revelationPlace"] = surah_df["type"].str.strip('"').apply(wrap)
new_surah["chronologicalOrder"] = surah_df["order"].astype(int)
new_surah["rukuCount"] = surah_df["rukus"].astype(int)

# hasBismillah → default 1, except Surah 9
new_surah["hasBismillah"] = 1
new_surah.loc[new_surah["surahId"] == 9, "hasBismillah"] = 0

# mukattaatLetters from map
new_surah["mukattaatLetters"] = new_surah["surahId"].map(mukattaat_map).fillna("").apply(wrap)

# merge ayah ranges
new_surah = new_surah.merge(ayah_ranges, how="left", left_on="surahId", right_on="surahId")

# Save to CSV
new_surah.to_csv(output_file, index=False, encoding="utf-8-sig")

print(f"✅ Generated {output_file} with start/end ayah IDs + triple-quoted strings")
