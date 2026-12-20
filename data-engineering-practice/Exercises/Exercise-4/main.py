import csv
import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


def find_json_files(root):
  """Recursively find every .json file under root (the ragged directory)."""
  # Same as glob(f"{root}/**/*.json", recursive=True), sorted for stable output.
  return sorted(Path(root).rglob("*.json"))


def flatten(value, parent_key="", sep="_"):
  """Flatten nested dicts/lists into a single-level dict.

  {"geolocation": {"type": "Point", "coordinates": [6.08, 50.77]}}
  -> {"geolocation_type": "Point",
      "geolocation_coordinates_0": 6.08,
      "geolocation_coordinates_1": 50.77}
  """
  items = {}
  if isinstance(value, dict):
    for key, sub in value.items():
      new_key = f"{parent_key}{sep}{key}" if parent_key else str(key)
      items.update(flatten(sub, new_key, sep))
  elif isinstance(value, list):
    for i, sub in enumerate(value):
      new_key = f"{parent_key}{sep}{i}" if parent_key else str(i)
      items.update(flatten(sub, new_key, sep))
  else:
    items[parent_key] = value
  return items


def json_to_rows(data):
  """A JSON file may hold one object or a list of objects -> list of flat rows."""
  records = data if isinstance(data, list) else [data]
  return [flatten(record) for record in records]


def write_csv(rows, csv_path):
  # Union of keys across rows, in first-seen order, so no column is lost.
  header = list(dict.fromkeys(key for row in rows for key in row))
  with open(csv_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=header)
    writer.writeheader()
    writer.writerows(rows)


def convert(json_path):
  """Convert one .json file to a .csv file next to it; return the csv path."""
  with open(json_path, encoding="utf-8") as f:
    data = json.load(f)  # json.load takes a file object, json.loads takes a str
  csv_path = json_path.with_suffix(".csv")
  write_csv(json_to_rows(data), csv_path)
  return csv_path


def main():
  json_files = find_json_files(DATA_DIR)
  print(f"Found {len(json_files)} json files")
  for json_path in json_files:
    csv_path = convert(json_path)
    print(f"{json_path.relative_to(DATA_DIR.parent)} -> {csv_path.relative_to(DATA_DIR.parent)}")


if __name__ == "__main__":
  main()
