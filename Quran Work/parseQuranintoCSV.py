import xml.etree.ElementTree as ET
import csv

# Input XML file
xml_file = "quran-simple.xml"
# Output CSV file
csv_file = "quran.csv"

tree = ET.parse(xml_file)
root = tree.getroot()

rows = []
global_id = 1

for sura in root.findall("sura"):
    surah_id = int(sura.get("index"))
    for aya in sura.findall("aya"):
        row = {
            "globalAyahId": global_id,
            "surahId": surah_id,
            "indexInSurah": int(aya.get("index")),
            "text": f'"""{aya.get("text")}"""'
        }
        rows.append(row)
        global_id += 1

# Write to CSV
with open(csv_file, mode="w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print(f"✅ Quran CSV file generated without bismillah column: {csv_file}")