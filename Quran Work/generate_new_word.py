#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate a full, all-in-one word-by-word Quran CSV from an ayah-level CSV.
- First does a safe "pre-clean" to remove repeated/dangling quotes.
- Then loads with pandas, normalizes text fields, computes ayah-level boundaries.
- Splits each ayah into words and produces a single CSV with many columns:
  (text variants, navigation ids, many flags, tajweed/morphology placeholders).
"""
from __future__ import annotations
import re
import io
import unicodedata
import pandas as pd
from typing import List, Dict, Optional

# ----------------------
# CONFIG: input / output
# ----------------------
INPUT_AYAH_CSV = "newAyah.csv"   # change to your ayah-level CSV path
OUTPUT_WORD_CSV = "word_by_word_full.csv"  # final output

# ----------------------
# CONSTANTS / LOOKUPS
# ----------------------
# Normalized set of Muqatta'at (normalized to no-tashkeel, no tatweel, lowercase-like)
MUQATTAAT_RAW = [
    "ص", "ق", "ن",                # single
    "طس", "يس", "حم", "طه",      # two-letter / two-like
    "الم", "الر", "طسم",          # three-letter
    "المص", "المر",               # four-letter
    "كهيعص", "عسق",              # five-letter composite (khyias.. and parts)
    # include separated parts too to catch split cases:
    "حم", "عسق"
]
# Normalize muqattaat into a set for comparisons
def normalize_for_matching(s: str) -> str:
    if s is None:
        return ""
    s = str(s)
    s = unicodedata.normalize("NFC", s)
    # remove common diacritics and tatweel and punctuation for matching
    s = re.sub(TASHKEEL_RE, "", s)
    s = s.replace("\u0640", "")  # tatweel
    s = re.sub(r"\s+", "", s)
    s = s.strip()
    return s

# We'll define TASHKEEL_RE below (needs to be top-level) — but Python needs it earlier,
# so we'll define a placeholder first and then set it properly below.
TASHKEEL_RE = r"[ًٌٍَُِّْۖۗۚۛۜ۟۠ۙۘۥۤۖۗ]"  # will be replaced by more complete below

# ----------------------
# utility functions
# ----------------------

def normalize_csv_quotes_text(raw_text: str) -> str:
    """
    Basic pre-clean of raw CSV text (string):
    - compress sequences of quotes adjacent to commas / line starts/ends
    - replace repeated double-quotes groups with a single quote character where safe
    This is a conservative pre-clean to fix files like: ,
    """
    if raw_text is None:
        return ""
    content = raw_text

    # 1) Normalize unicode form
    content = unicodedata.normalize("NFC", content)

    # 2) Replace CRLF with LF
    content = content.replace("\r\n", "\n").replace("\r", "\n")

    # 3) Reduce sequences of quotes that directly follow a comma or start-of-line
    #    or immediately precede a comma or end-of-line, down to a single quote.
    #    This avoids breaking internal quotes that may be escaped.
    content = re.sub(r'(?m)(^|,)\s*"+', r'\1"', content)
    content = re.sub(r'"+\s*(,|$)', r'"\1', content)

    # 4) Also collapse excessive repeated quotes anywhere to a single quote
    #    BUT only for long runs (5+), to avoid changing reasonable "" escapes.
    content = re.sub(r'"{5,}', '"', content)

    return content

def strip_outer_quotes(s: Optional[str]) -> str:
    """Remove leading/trailing double quotes (any count) and surrounding whitespace."""
    if s is None:
        return ""
    s = str(s).strip()
    # Remove leading/trailing double quotes or single quotes
    s = re.sub(r'^"+', '', s)
    s = re.sub(r'"+$', '', s)
    s = s.strip()
    return s

# Full tashkeel regex (covers most Arabic diacritic ranges)
TASHKEEL_RE = r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u08D4-\u08E1\u08FF\u06E9\u06EA\u06EB\u06EC\u06EF\u06D8\u06E7\u06E8]'

# remove tashkeel (diacritics) function
def remove_tashkeel(text: Optional[str]) -> str:
    if text is None:
        return ""
    s = str(text)
    s = unicodedata.normalize("NFC", s)
    s = re.sub(TASHKEEL_RE, "", s)
    # remove tatweel (kashida)
    s = s.replace("\u0640", "")
    # normalize whitespace
    s = re.sub(r"\s+", " ", s).strip()
    return s

# strip punctuation around a token (leading/trailing)
PUNCTUATION_CHARS = "".join([
    '"', "'", "“", "”", "«", "»", "(", ")", "[", "]", "{", "}", ",", ".", "?", "!", ":", ";",
    "،", "؛", "؟", "ـ", "…", "ـ", "‘", "’", "—", "-", "—", "«", "»", "ۖ", "ۗ", "ۚ", "ۛ", "ۜ", "۞", "۩", "۟"
])
PUNCT_RE = re.compile(rf'^[{re.escape(PUNCTUATION_CHARS)}]+|[{re.escape(PUNCTUATION_CHARS)}]+$')

def strip_punct(token: str) -> str:
    if token is None:
        return ""
    t = token.strip()
    t = PUNCT_RE.sub("", t)
    t = t.strip()
    return t

# prepare normalized muqattaat set
MUQATTAAT_SET = set(normalize_for_matching(x) for x in MUQATTAAT_RAW)

def detect_muqattaat(normalized_word: str) -> bool:
    """Return True if normalized_word matches known muqattaat parts."""
    if not normalized_word:
        return False
    w = normalized_word
    # direct membership
    if w in MUQATTAAT_SET:
        return True
    # sometimes muqattaat appear with extra marks, so test substring equality
    # also check if the word consists only of letters that form a known muqattaat when joined
    for m in MUQATTAAT_SET:
        if w == m:
            return True
    return False

# detect basmala sequence in an ayah (normalized no-tashkeel, concatenated)
BASMALA_SEQUENCE = normalize_for_matching("بسم الله الرحمن الرحيم")
BASMALA_PARTS_NORMALIZED = [normalize_for_matching(p) for p in ["بسم", "الله", "الرحمن", "الرحيم"]]

def ayah_has_basmala(ayah_text_no_tashkeel: str) -> bool:
    """Return True if the basmala sequence is present in the ayah's no-tashkeel text."""
    if not ayah_text_no_tashkeel:
        return False
    s = normalize_for_matching(ayah_text_no_tashkeel)
    return BASMALA_SEQUENCE in s

def split_words_preserve(text: str) -> List[str]:
    """
    Split an Arabic ayah string into tokens (words) by whitespace.
    Returns list of tokens (not further removing internal punctuation).
    """
    if text is None:
        return []
    text = str(text).strip()
    if text == "":
        return []
    # split on whitespace
    tokens = re.split(r'\s+', text)
    tokens = [t for t in tokens if t != ""]
    return tokens

# ----------------------
# MAIN pipeline
# ----------------------

def generate_word_by_word_csv(input_csv: str, output_csv: str):
    # 1) Pre-clean raw CSV text to fix repeated quotes / dangling quotes
    with open(input_csv, "r", encoding="utf-8-sig") as f:
        raw = f.read()

    cleaned_raw = normalize_csv_quotes_text(raw)

    # load via pandas from in-memory buffer (safe parsing)
    df = pd.read_csv(io.StringIO(cleaned_raw), dtype=str, keep_default_na=False, na_values=[""])
    # standardize column names trimming whitespace
    df.columns = [c.strip() for c in df.columns]

    # ensure numeric columns as ints where possible
    def to_int_col(colname, fill=-1):
        if colname in df.columns:
            df[colname] = df[colname].replace("", pd.NA)
            df[colname] = pd.to_numeric(df[colname], errors="coerce").astype("Int64")
        else:
            df[colname] = pd.NA

    # ensure these columns exist
    expected_cols = [
        "globalAyahId","surahId","ayahNumberInSurah","textArabic","ayahKey",
        "juzId","pageNumber","rukuId","hizbQuarterId","manzilId",
        "isSajda","sajdaType","textArabicUthmani","textArabicNoTashkeel","wordCount","charCount"
    ]
    for c in expected_cols:
        if c not in df.columns:
            df[c] = pd.NA

    to_int_col("globalAyahId")
    to_int_col("surahId")
    to_int_col("ayahNumberInSurah")
    to_int_col("juzId")
    to_int_col("pageNumber")
    to_int_col("rukuId")
    to_int_col("hizbQuarterId")
    to_int_col("manzilId")
    # isSajda might be 0/1 or text
    if "isSajda" in df.columns:
        df["isSajda"] = df["isSajda"].replace({"": pd.NA})
        df["isSajda"] = pd.to_numeric(df["isSajda"], errors="coerce").fillna(0).astype(int)
    else:
        df["isSajda"] = 0

    # 2) Clean text fields (strip outer quotes etc.)
    for col in ["textArabic", "textArabicUthmani", "textArabicNoTashkeel", "sajdaType", "ayahKey"]:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: strip_outer_quotes(x) if pd.notna(x) else "")

    # Some files may put extra quote pairs inside the field; remove repeated double quotes
    df["textArabic"] = df["textArabic"].apply(lambda s: re.sub(r'"+', '"', s) if isinstance(s, str) else s)
    df["textArabicUthmani"] = df["textArabicUthmani"].apply(lambda s: re.sub(r'"+', '"', s) if isinstance(s, str) else s)
    df["textArabicNoTashkeel"] = df["textArabicNoTashkeel"].apply(lambda s: re.sub(r'"+', '"', s) if isinstance(s, str) else s)

    # compute ayah-level normalized no-tashkeel (we'll compute fresh to avoid errors)
    df["ayahTextNoTashkeelComputed"] = df["textArabic"].apply(lambda s: remove_tashkeel(s) if pd.notna(s) else "")

    # sort by globalAyahId to ensure correct order
    df = df.sort_values("globalAyahId").reset_index(drop=True)

    # 3) Precompute ayah-level boundary maps (min/max globalAyahId per surah/juz/ruku/hizb/manzil/page)
    # convert globalAyahId to int
    df["globalAyahId"] = df["globalAyahId"].astype("Int64")

    # map: surah -> (min,max) globalAyahId
    surah_groups = df.groupby("surahId", dropna=False)["globalAyahId"]
    surah_min = surah_groups.min().to_dict()
    surah_max = surah_groups.max().to_dict()

    # juz
    juz_groups = df.groupby("juzId", dropna=False)["globalAyahId"]
    juz_min = juz_groups.min().to_dict()
    juz_max = juz_groups.max().to_dict()

    # ruku
    ruku_groups = df.groupby("rukuId", dropna=False)["globalAyahId"]
    ruku_min = ruku_groups.min().to_dict()
    ruku_max = ruku_groups.max().to_dict()

    # hizb quarter
    hizb_groups = df.groupby("hizbQuarterId", dropna=False)["globalAyahId"]
    hizb_min = hizb_groups.min().to_dict()
    hizb_max = hizb_groups.max().to_dict()

    # manzil
    manzil_groups = df.groupby("manzilId", dropna=False)["globalAyahId"]
    manzil_min = manzil_groups.min().to_dict()
    manzil_max = manzil_groups.max().to_dict()

    # page
    page_groups = df.groupby("pageNumber", dropna=False)["globalAyahId"]
    page_min = page_groups.min().to_dict()
    page_max = page_groups.max().to_dict()

    # 4) Iterate ayah-by-ayah and produce word rows
    word_rows: List[Dict] = []
    global_word_id = 1
    total_ayahs = len(df)

    for idx, ay in df.iterrows():
        ayah_id = int(ay["globalAyahId"]) if pd.notna(ay["globalAyahId"]) else None
        surah_id = int(ay["surahId"]) if pd.notna(ay["surahId"]) else None
        ayah_no = int(ay["ayahNumberInSurah"]) if pd.notna(ay["ayahNumberInSurah"]) else None
        ayahKey = ay.get("ayahKey") if pd.notna(ay.get("ayahKey")) else f"{surah_id}:{ayah_no}"

        # choose the authoritative ayah text (prefer textArabic column)
        ayah_text = ay.get("textArabic") if pd.notna(ay.get("textArabic")) else ""
        ayah_text_uth = ay.get("textArabicUthmani") if pd.notna(ay.get("textArabicUthmani")) else ""
        ayah_text_notash = remove_tashkeel(ayah_text) if ayah_text else (ay.get("textArabicNoTashkeel") or "")

        # split words by whitespace
        tokens = split_words_preserve(ayah_text)

        # uthmani اگر available ہو تو align کریں، ورنہ empty
        tokens_uth = split_words_preserve(ayah_text_uth) if ayah_text_uth else [""] * len(tokens)

        # noTashkeel ہمیشہ master کے مطابق
        tokens_notash = [remove_tashkeel(t) for t in tokens]
        
        # fallback: if tokens_notash empty but tokens present, compute wordwise
        if not tokens_notash and tokens:
            tokens_notash = [remove_tashkeel(t) for t in tokens]



        # if Uthmani tokens length mismatch, we will align best-effort:
        use_uthmani_tokens = tokens_uth if len(tokens_uth) == len(tokens) else None

        ayah_word_count = len(tokens)  # number of tokens as words
        # If original CSV had wordCount and it differs, we'll log but still use our tokenization
        try:
            raw_word_count = int(ay.get("wordCount")) if pd.notna(ay.get("wordCount")) and str(ay.get("wordCount")).strip() != "" else None
        except Exception:
            raw_word_count = None

        # detect if ayah contains basmala sequence
        ayah_has_bsm = ayah_has_basmala(ayah_text_notash)

        # For each token, create the word row
        for widx, token in enumerate(tokens, start=1):
            text_token = token
            uth_token = (use_uthmani_tokens[widx-1] if use_uthmani_tokens is not None else (tokens_uth[widx-1] if widx-1 < len(tokens_uth) else ""))
            notash_token = tokens_notash[widx-1] if widx-1 < len(tokens_notash) else remove_tashkeel(text_token)

            # basic normalized forms for matching
            normalized_for_match = normalize_for_matching(notash_token)

            # counts
            char_count = len(text_token.replace(" ", ""))
            letter_count = len(re.sub(TASHKEEL_RE, "", text_token).replace(" ", ""))

            # ayah-level boundary booleans via maps
            is_surah_start_ayah = (surah_min.get(surah_id) == ayah_id)
            is_surah_end_ayah = (surah_max.get(surah_id) == ayah_id)
            is_juz_start_ayah = (juz_min.get(ay.get("juzId")) == ayah_id)
            is_juz_end_ayah = (juz_max.get(ay.get("juzId")) == ayah_id)
            is_ruku_start_ayah = (ruku_min.get(ay.get("rukuId")) == ayah_id)
            is_ruku_end_ayah = (ruku_max.get(ay.get("rukuId")) == ayah_id)
            is_hizb_start_ayah = (hizb_min.get(ay.get("hizbQuarterId")) == ayah_id)
            is_hizb_end_ayah = (hizb_max.get(ay.get("hizbQuarterId")) == ayah_id)
            is_manzil_start_ayah = (manzil_min.get(ay.get("manzilId")) == ayah_id)
            is_manzil_end_ayah = (manzil_max.get(ay.get("manzilId")) == ayah_id)
            is_page_start_ayah = (page_min.get(ay.get("pageNumber")) == ayah_id)
            is_page_end_ayah = (page_max.get(ay.get("pageNumber")) == ayah_id)

            # word-level derived booleans
            isAyahStart = (widx == 1)
            isAyahEnd = (widx == ayah_word_count)
            isSurahStart = (is_surah_start_ayah and isAyahStart)
            isSurahEnd = (is_surah_end_ayah and isAyahEnd)
            isJuzStart = (is_juz_start_ayah and isAyahStart)
            isJuzEnd = (is_juz_end_ayah and isAyahEnd)
            isRukuStart = (is_ruku_start_ayah and isAyahStart)
            isRukuEnd = (is_ruku_end_ayah and isAyahEnd)
            isHizbQuarterStart = (is_hizb_start_ayah and isAyahStart)
            isHizbQuarterEnd = (is_hizb_end_ayah and isAyahEnd)
            isManzilStart = (is_manzil_start_ayah and isAyahStart)
            isManzilEnd = (is_manzil_end_ayah and isAyahEnd)
            isPageStart = (is_page_start_ayah and isAyahStart)
            isPageEnd = (is_page_end_ayah and isAyahEnd)

            # isBasmala: if the ayah contains basmala sequence, mark the words that belong to that phrase
            isBasmala = False
            if ayah_has_bsm:
                # if normalized token is one of basmala parts (بسم, الله, الرحمن, الرحيم)
                if normalized_for_match in BASMALA_PARTS_NORMALIZED:
                    isBasmala = True
                # also allow combined tokens (rare)
                if normalize_for_matching(text_token).replace(" ", "") == BASMALA_SEQUENCE:
                    isBasmala = True

            # isMuqattaat detection
            isMuqattaat = detect_muqattaat(normalized_for_match)

            # isSajda from ayah
            isSajda = bool(int(ay.get("isSajda"))) if (ay.get("isSajda") is not None and str(ay.get("isSajda")).strip() != "") else False
            sajdaType = ay.get("sajdaType") if pd.notna(ay.get("sajdaType")) and ay.get("sajdaType") not in ("", "none") else ""

            row = {
                # core ids
                "globalWordId": global_word_id,
                "globalAyahId": ayah_id,
                "surahId": surah_id,
                "ayahNumberInSurah": ayah_no,
                "wordNumberInAyah": widx,
                "ayahKey": ayahKey,

                # navigation
                "juzId": int(ay.get("juzId")) if pd.notna(ay.get("juzId")) else pd.NA,
                "pageNumber": int(ay.get("pageNumber")) if pd.notna(ay.get("pageNumber")) else pd.NA,
                "rukuId": int(ay.get("rukuId")) if pd.notna(ay.get("rukuId")) else pd.NA,
                "hizbQuarterId": int(ay.get("hizbQuarterId")) if pd.notna(ay.get("hizbQuarterId")) else pd.NA,
                "manzilId": int(ay.get("manzilId")) if pd.notna(ay.get("manzilId")) else pd.NA,

                # mushaf variant placeholders (left empty; fill later with mapping if available)
                "page15PageNumber": pd.NA,
                "page15LineNumber": pd.NA,
                "page16PageNumber": pd.NA,
                "page16LineNumber": pd.NA,

                # text variants
                "textArabic": text_token,
                "textArabicUthmani": uth_token if uth_token else "",
                "textArabicNoTashkeel": notash_token,

                "wordLength": letter_count,
                "charCount": char_count,

                # flags (word-level)
                "isAyahStart": int(isAyahStart),
                "isAyahEnd": int(isAyahEnd),
                "isSurahStart": int(isSurahStart),
                "isSurahEnd": int(isSurahEnd),
                "isJuzStart": int(isJuzStart),
                "isJuzEnd": int(isJuzEnd),
                "isRukuStart": int(isRukuStart),
                "isRukuEnd": int(isRukuEnd),
                "isHizbQuarterStart": int(isHizbQuarterStart),
                "isHizbQuarterEnd": int(isHizbQuarterEnd),
                "isManzilStart": int(isManzilStart),
                "isManzilEnd": int(isManzilEnd),
                "isPageStart": int(isPageStart),
                "isPageEnd": int(isPageEnd),

                # line-level flags (placeholders)
                "isLineStart15": pd.NA,
                "isLineEnd15": pd.NA,
                "isLineStart16": pd.NA,
                "isLineEnd16": pd.NA,

                # basmala & muqattaat & sajda
                "isBasmala": int(isBasmala),
                "isMuqattaat": int(isMuqattaat),
                "isSajda": int(isSajda),
                "sajdaType": sajdaType or "",
            }

            word_rows.append(row)
            global_word_id += 1

    # 5) Final DataFrame and save
    words_df = pd.DataFrame(word_rows)

    # order columns in a reasonable, human-friendly order
    cols_order = [
        "globalWordId","globalAyahId","surahId","ayahNumberInSurah","wordNumberInAyah","ayahKey",
        "juzId","pageNumber","rukuId","hizbQuarterId","manzilId",
        "page15PageNumber","page15LineNumber","page16PageNumber","page16LineNumber",
        "textArabic","textArabicUthmani","textArabicNoTashkeel",
        "wordLength","charCount",
        "isAyahStart","isAyahEnd","isSurahStart","isSurahEnd","isJuzStart","isJuzEnd",
        "isRukuStart","isRukuEnd","isHizbQuarterStart","isHizbQuarterEnd","isManzilStart","isManzilEnd",
        "isPageStart","isPageEnd","isLineStart15","isLineEnd15","isLineStart16","isLineEnd16",
        "isBasmala","isMuqattaat","isSajda","sajdaType"
    ]
    # keep only available columns in that order and then any extra columns if present
    final_cols = [c for c in cols_order if c in words_df.columns] + [c for c in words_df.columns if c not in cols_order]
    words_df = words_df[final_cols]

    # Save to CSV
    words_df.to_csv(output_csv, index=False, encoding="utf-8-sig")

    print("✅ Finished.")
    print(f"Generated {len(words_df)} word rows and saved to: {output_csv}")
    # some stats
    total_words = len(words_df)
    total_ayahs_out = df["globalAyahId"].nunique()
    print(f"Total ayahs processed: {total_ayahs_out}; total words: {total_words}")

# ----------------------
# Run the generator (if script executed)
# ----------------------
if __name__ == "__main__":
    # Change INPUT_AYAH_CSV variable above to point at your ayah CSV file.
    generate_word_by_word_csv(INPUT_AYAH_CSV, OUTPUT_WORD_CSV)