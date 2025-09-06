import xml.etree.ElementTree as ET
import csv
import sys
import os

def xml_to_csv(xml_file: str, csv_file: str):
    tree = ET.parse(xml_file)
    root = tree.getroot()

    rows = []
    # get all child elements (like <item>, <juz>, <sajda>, <ruku>, etc.)
    for elem in root:
        row = {}
        for key, value in elem.attrib.items():
            # wrap text fields in triple quotes
            if value and not value.isdigit():
                row[key] = f'"""{value}"""'
            else:
                row[key] = value
        rows.append(row)

    if not rows:
        print(f"⚠️ No data found in {xml_file}")
        return

    # write to CSV
    with open(csv_file, mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"✅ Converted {xml_file} → {csv_file}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python xml_to_csv_generic.py input.xml [output.csv]")
        sys.exit(1)

    xml_input = sys.argv[1]
    csv_output = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(xml_input)[0] + ".csv"

    xml_to_csv(xml_input, csv_output)
