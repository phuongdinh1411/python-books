"""
Step 0: Generate a large test CSV file (~200MB, 3M rows of sales data).
Run once before anything else:  python generate_data.py
"""

import csv
import random
import time
from pathlib import Path

CATEGORIES = ["electronics", "clothing", "food", "sports", "books"]
PRODUCTS = [f"product_{i:05d}" for i in range(1_000)]


def generate_large_csv(path: str, num_rows: int = 3_000_000) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Generating {num_rows:,} rows → {path} ...")
    start = time.time()

    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "category", "amount", "quantity", "timestamp"])

        for i in range(num_rows):
            writer.writerow([
                random.choice(PRODUCTS),
                random.choice(CATEGORIES),
                round(random.uniform(1.0, 999.99), 2),
                random.randint(1, 100),
                int(time.time()) - random.randint(0, 86_400 * 365),
            ])

            if i % 500_000 == 0 and i > 0:
                print(f"  {i:,} / {num_rows:,} rows ...")

    size_mb = path.stat().st_size / (1024 * 1024)
    print(f"Done in {time.time() - start:.1f}s — {size_mb:.0f} MB")


if __name__ == "__main__":
    generate_large_csv("data/sales.csv", num_rows=3_000_000)
