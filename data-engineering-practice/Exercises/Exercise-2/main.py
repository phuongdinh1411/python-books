import os
from dataclasses import dataclass
from datetime import datetime
from io import StringIO
from urllib.parse import urljoin

import pandas as pd
import requests

BASE_URL = "https://www.ncei.noaa.gov/data/local-climatological-data/access/2021/"
DOWNLOAD_DIR = "downloads"
TIMEOUT = (10, 120)  # (connect, read) seconds; never call requests without one


def fetch_listing(url: str) -> str:
  resp = requests.get(url, timeout=TIMEOUT)
  resp.raise_for_status()
  return resp.text


def parse_listing(html: str) -> pd.DataFrame:
  """One row per CSV in the directory listing: name, href, modified, size."""
  [raw] = pd.read_html(
    StringIO(html), extract_links="body"
  )  # one <table>; cells are (text, href)
  df = pd.DataFrame(
    {
      "name": raw["Name"].str[0],
      "href": raw["Name"].str[1],
      "modified": pd.to_datetime(
        raw["Last modified"].str[0], format="%Y-%m-%d %H:%M", errors="coerce"
      ),
      "size": pd.to_numeric(raw["Size"].str[0], errors="coerce").astype("Int64"),
    }
  )
  is_csv = df["href"].fillna("").str.endswith(".csv")
  return df[is_csv & df["modified"].notna()].reset_index(drop=True)


def pick_latest(listing: pd.DataFrame, base_url: str) -> pd.Series:
  """Most recent `modified`; ties broken by the alphabetically first name."""
  if listing.empty:
    raise ValueError("no CSV files found in the listing")
  row = listing.sort_values(["modified", "name"], ascending=[False, True]).iloc[0]
  row["url"] = urljoin(base_url, row["href"])
  return row


def download(url: str, dest_dir: str) -> str:
  os.makedirs(dest_dir, exist_ok=True)
  path = os.path.join(dest_dir, url.rsplit("/", 1)[-1])
  tmp = path + ".part"
  with requests.get(url, stream=True, timeout=TIMEOUT) as resp:
    resp.raise_for_status()
    with open(tmp, "wb") as f:
      for chunk in resp.iter_content(chunk_size=1 << 20):
        f.write(chunk)
  os.replace(tmp, path)  # only a complete file ever gets the real name
  return path


def hottest(df: pd.DataFrame, column: str = "HourlyDryBulbTemperature") -> pd.DataFrame:
  """All rows tied for the highest numeric value; missing / non-numeric values ignored."""
  temp = pd.to_numeric(df[column], errors="coerce")  # "M", "", "23s" -> NaN
  if temp.isna().all():
    raise ValueError(f"no numeric values in {column}")
  return df[temp == temp.max()]


def run() -> None:
  listing = parse_listing(fetch_listing(BASE_URL))
  record = pick_latest(listing, BASE_URL)
  path = download(record.url, DOWNLOAD_DIR)

  data = pd.read_csv(path, low_memory=False)
  result = hottest(data)

  with pd.option_context("display.max_columns", None, "display.width", 200):
    print(result[["STATION", "DATE", "NAME", "HourlyDryBulbTemperature"]])


def main():
  run()


if __name__ == "__main__":
  main()
