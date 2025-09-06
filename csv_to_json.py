import csv
import json
import math

# CSV file path
csv_file = "input.csv"
# Output prefix
output_prefix = "output_part"

# Hardcoded keys in order
keys = [
    "id",
    "textAr",
    "titleEn",
    "titleUr",
    "isQuran",
    "isHadith",
    "reference",
    "charCount",
    "transliteration",
    "translationEnglish",
    "translationUrdu",
    "rewards",
    "qualities",
    "hadith",
    "hadithReference",
    "hadithTranslationUr",
    "hadithTranslationEn"
]

objects = []

with open(csv_file, mode="r", encoding="utf-8-sig") as f:
    reader = csv.reader(f)
    next(reader)  # skip header row

    for row in reader:
        obj = {}
        for i, key in enumerate(keys):
            value = row[i].strip() if i < len(row) else None

            # Convert booleans
            if key in ["isQuran", "isHadith"]:
                obj[key] = True if value and value.lower() in ["true", "1", "yes", "y", "✅"] else False

            # Convert lists (index 11, 12)
            elif key in ["rewards", "qualities"]:
                if value:
                    cleaned = value.replace("[", "").replace("]", "").replace('"', "").replace("'", "")
                    obj[key] = [v.strip() for v in cleaned.split(",") if v.strip()]
                else:
                    obj[key] = []

            # Convert integers
            elif key == "charCount":
                try:
                    obj[key] = int(value)
                except:
                    obj[key] = None

            # Empty/null
            elif value == "" or (value and value.lower() == "null"):
                obj[key] = None

            else:
                # Special cleanup for textAr (index 1) and hadith (index 13)
                if i in [1, 13] and value:
                    cleaned = value.strip()
                    # Remove surrounding escaped quotes
                    if cleaned.startswith('"') and cleaned.endswith('"'):
                        cleaned = cleaned[1:-1]
                    cleaned = cleaned.replace('\\"', '"').replace("''", "'")
                    obj[key] = cleaned
                else:
                    obj[key] = value

        objects.append(obj)

# Split into chunks of 10
chunk_size = 20
total_chunks = math.ceil(len(objects) / chunk_size)

for i in range(total_chunks):
    chunk = objects[i*chunk_size:(i+1)*chunk_size]
    file_name = f"{output_prefix}_{i+1}.json"
    with open(file_name, "w", encoding="utf-8") as f:
        json.dump(chunk, f, ensure_ascii=False, indent=2)
    print(f"✅ Saved {file_name} with {len(chunk)} objects")

print("🎉 All JSON chunks created successfully without extra \\\" in textAr/hadith!")