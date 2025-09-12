import sqlite3
import pandas as pd

# Input CSVs
csv_files = {
    "Surah": "newSurah.csv",
    "Ayah": "newAyah.csv",
    "Juz": "newJuz.csv", 
    "Page": "newPage.csv",
    "Ruku": "newRuku.csv",
    "HizbQuarter": "newHizb.csv",
    "Manzil": "newManzil.csv"
}

# Output DB - This will be your SINGLE database
db_file = "quran.db"


# --- Create complete schema for single database ---
schema = """

-- room_master_table (Room keeps identity hash here at runtime)
CREATE TABLE IF NOT EXISTS room_master_table (id INTEGER PRIMARY KEY, identity_hash TEXT);

CREATE TABLE Surah (
    surahId INTEGER NOT NULL PRIMARY KEY,
    nameArabic TEXT NOT NULL,
    nameTransliteration TEXT,
    nameEnglish TEXT,
    ayahCount INTEGER NOT NULL,
    revelationPlace TEXT,
    chronologicalOrder INTEGER,
    rukuCount INTEGER,
    hasBismillah INTEGER NOT NULL DEFAULT 1,
    mukattaatLetters TEXT,
    startGlobalAyahId INTEGER NOT NULL,
    endGlobalAyahId INTEGER NOT NULL
);

CREATE INDEX idx_surah_name_english ON Surah(nameEnglish);
CREATE INDEX idx_surah_name_arabic ON Surah(nameArabic);
CREATE INDEX idx_surah_revelation ON Surah(revelationPlace);

CREATE TABLE Juz (
    juzId INTEGER NOT NULL PRIMARY KEY,
    startGlobalAyahId INTEGER NOT NULL,
    endGlobalAyahId INTEGER NOT NULL,
    juzName TEXT,
    transliteration TEXT,
    translationUr TEXT,
    translationEn TEXT
);
CREATE INDEX idx_juz_start ON Juz(startGlobalAyahId);
CREATE INDEX idx_juz_end ON Juz(endGlobalAyahId);


CREATE TABLE Page (
    pageNumber INTEGER NOT NULL PRIMARY KEY,
    startGlobalAyahId INTEGER NOT NULL,
    endGlobalAyahId INTEGER NOT NULL
);
CREATE INDEX idx_page_start ON Page(startGlobalAyahId);
CREATE INDEX idx_page_end ON Page(endGlobalAyahId);


CREATE TABLE Ruku (
    rukuId INTEGER NOT NULL PRIMARY KEY,
    surahId INTEGER NOT NULL,
    rukuNumberInSurah INTEGER,
    startGlobalAyahId INTEGER NOT NULL,
    endGlobalAyahId INTEGER NOT NULL
);
CREATE INDEX idx_ruku_surah ON Ruku(surahId);
CREATE INDEX idx_ruku_start ON Ruku(startGlobalAyahId);
CREATE INDEX idx_ruku_end ON Ruku(endGlobalAyahId);


CREATE TABLE HizbQuarter (
    hizbQuarterId INTEGER NOT NULL PRIMARY KEY,
    hizbNumber INTEGER NOT NULL,
    quarterNumberInHizb INTEGER NOT NULL,
    startGlobalAyahId INTEGER NOT NULL,
    endGlobalAyahId INTEGER NOT NULL
);
CREATE INDEX idx_hizb_number ON HizbQuarter(hizbNumber);
CREATE INDEX idx_hizb_start ON HizbQuarter(startGlobalAyahId);
CREATE INDEX idx_hizb_end ON HizbQuarter(endGlobalAyahId);


CREATE TABLE Manzil (
    manzilId INTEGER NOT NULL PRIMARY KEY,
    startGlobalAyahId INTEGER NOT NULL,
    endGlobalAyahId INTEGER NOT NULL
);
CREATE INDEX idx_manzil_start ON Manzil(startGlobalAyahId);
CREATE INDEX idx_manzil_end ON Manzil(endGlobalAyahId);


CREATE TABLE Ayah (
    globalAyahId INTEGER NOT NULL PRIMARY KEY,
    surahId INTEGER NOT NULL,
    ayahNumberInSurah INTEGER NOT NULL,
    ayahKey TEXT UNIQUE NOT NULL,
    juzId INTEGER NOT NULL,
    pageNumber INTEGER,
    rukuId INTEGER,
    hizbQuarterId INTEGER,
    manzilId INTEGER,
    isSajda INTEGER NOT NULL DEFAULT 0,
    sajdaType TEXT NOT NULL DEFAULT 'none',
    textArabic TEXT NOT NULL,
    textArabicUthmani TEXT,
    textArabicNoTashkeel TEXT,
    wordCount INTEGER,
    charCount INTEGER
);

CREATE INDEX idx_ayah_surah ON Ayah(surahId);
CREATE INDEX idx_ayah_juz ON Ayah(juzId);
CREATE INDEX idx_ayah_page ON Ayah(pageNumber);
CREATE INDEX idx_ayah_ruku ON Ayah(rukuId);
CREATE INDEX idx_ayah_hizb ON Ayah(hizbQuarterId);
CREATE INDEX idx_ayah_manzil ON Ayah(manzilId);
CREATE INDEX idx_ayah_key ON Ayah(ayahKey);
CREATE INDEX idx_ayah_surah_ayah ON Ayah(surahId, ayahNumberInSurah);

"""



# --- Build the complete database ---
conn = sqlite3.connect(db_file)
cur = conn.cursor()

# Drop existing tables if any
cur.executescript("""
DROP TABLE IF EXISTS Ayah;
DROP TABLE IF EXISTS Surah;
DROP TABLE IF EXISTS Juz;
DROP TABLE IF EXISTS Page;
DROP TABLE IF EXISTS Ruku;
DROP TABLE IF EXISTS HizbQuarter;
DROP TABLE IF EXISTS Manzil;
DROP TABLE IF EXISTS room_master_table;
""")

# Create schema
cur.executescript(schema)

# --- Load Quran data ---
load_order = ["Surah", "Juz", "Page", "Ruku", "HizbQuarter", "Manzil", "Ayah"]

for table in load_order:
    file = csv_files[table]
    print(f"📥 Importing {file} → {table}")
    df = pd.read_csv(file)
    df.to_sql(table, conn, if_exists="append", index=False)

# ✅ Set Room's real identity hash (from 1.json)
cur.execute("""
INSERT OR REPLACE INTO room_master_table (id, identity_hash) 
VALUES (42, '4296096e4be2189174297ac931df9771')
""")
        
conn.commit()
conn.close()

print(f"✅ Complete database generated as {db_file}")
print("📋 This single database contains both Quran data and matches Room schema")