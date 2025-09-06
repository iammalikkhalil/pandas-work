import pandas as pd

# Input files
quran_file = "quran.csv"
juz_file = "newJuz.csv"
page_file = "newPage.csv"
ruku_file = "newRuku.csv"
hizb_file = "newHizb.csv"
manzil_file = "newManzil.csv"
sajda_file = "sajda.csv"
output_file = "newAyah.csv"

# Load CSVs
quran_df = pd.read_csv(quran_file)     # globalAyahId,surahId,indexInSurah,text
juz_df = pd.read_csv(juz_file)         # juzId,startGlobalAyahId,endGlobalAyahId
page_df = pd.read_csv(page_file)       # pageNumber,startGlobalAyahId,endGlobalAyahId
ruku_df = pd.read_csv(ruku_file)       # rukuId,surahId,rukuNumberInSurah,startGlobalAyahId,endGlobalAyahId
hizb_df = pd.read_csv(hizb_file)       # hizbQuarterId,hizbNumber,quarterNumberInHizb,startGlobalAyahId,endGlobalAyahId
manzil_df = pd.read_csv(manzil_file)   # manzilId,startGlobalAyahId,endGlobalAyahId
sajda_df = pd.read_csv(sajda_file)     # index,sura,aya,type

# --- 1. Start with Quran base ---
ayahs = quran_df.rename(columns={
    "globalAyahId": "globalAyahId",
    "surahId": "surahId",
    "indexInSurah": "ayahNumberInSurah",
    "text": "textArabic"
})
ayahs["ayahKey"] = ayahs["surahId"].astype(str) + ":" + ayahs["ayahNumberInSurah"].astype(str)

# --- 2. Map Juz ---
def map_id(df, colname):
    result = []
    for ayah_id in ayahs["globalAyahId"]:
        row = df[(df["startGlobalAyahId"] <= ayah_id) & (df["endGlobalAyahId"] >= ayah_id)]
        if not row.empty:
            result.append(int(row.iloc[0][colname]))
        else:
            result.append(None)
    return result

ayahs["juzId"] = map_id(juz_df, "juzId")
ayahs["pageNumber"] = map_id(page_df, "pageNumber")
ayahs["rukuId"] = map_id(ruku_df, "rukuId")
ayahs["hizbQuarterId"] = map_id(hizb_df, "hizbQuarterId")
ayahs["manzilId"] = map_id(manzil_df, "manzilId")

# --- 3. Sajda info ---
ayahs["isSajda"] = 0
ayahs["sajdaType"] = "none"

for _, row in sajda_df.iterrows():
    match = (ayahs["surahId"] == row["sura"]) & (ayahs["ayahNumberInSurah"] == row["aya"])
    ayahs.loc[match, "isSajda"] = 1
    ayahs.loc[match, "sajdaType"] = row["type"].strip('"')

# --- 4. Extra text processing ---
ayahs["textArabicUthmani"] = ""   # optional future addition
ayahs["textArabicNoTashkeel"] = ayahs["textArabic"].str.replace("[ًٌٍَُِّْـٰ]", "", regex=True)
ayahs["wordCount"] = ayahs["textArabic"].str.split().apply(len)
ayahs["charCount"] = ayahs["textArabic"].str.replace(" ", "").str.len()

# --- 5. Save ---
ayahs.to_csv(output_file, index=False, encoding="utf-8-sig")

print(f"✅ Generated {output_file} with {len(ayahs)} ayahs")
