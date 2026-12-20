"""Seed a local MinIO server with the Common Crawl files Exercise-3 needs.

- Downloads the real `wet.paths.gz` over public HTTPS (no AWS creds needed).
- Uploads it to s3://commoncrawl/crawl-data/CC-MAIN-2022-05/wet.paths.gz
- For the key on its first line, uploads either a small fake .wet.gz
  (default) or the real file if SEED_REAL_WET=1 (~100+ MB).
"""

import gzip
import io
import os
import time
import urllib.request

import boto3
from botocore.exceptions import ClientError

BUCKET = "commoncrawl"
PATHS_KEY = "crawl-data/CC-MAIN-2022-05/wet.paths.gz"
HTTPS_BASE = "https://data.commoncrawl.org/"


def object_exists(s3, key):
    try:
        s3.head_object(Bucket=BUCKET, Key=key)
        return True
    except ClientError:
        return False


def fake_wet_file(key):
    lines = [
        "WARC/1.0",
        "WARC-Type: conversion",
        f"WARC-Target-URI: http://example.com/{key}",
        "Content-Type: text/plain",
        "",
    ] + [f"Fake Common Crawl line {i}: hello from local MinIO" for i in range(1, 51)]
    return gzip.compress(("\n".join(lines) + "\n").encode("utf-8"))


def wait_for_s3(s3, attempts=30):
    for _ in range(attempts):
        try:
            s3.list_buckets()
            return
        except Exception:
            print("Waiting for MinIO...")
            time.sleep(1)
    raise RuntimeError("MinIO did not become ready")


def main():
    s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"])
    wait_for_s3(s3)

    try:
        s3.create_bucket(Bucket=BUCKET)
        print(f"Created bucket {BUCKET}")
    except ClientError as e:
        if e.response["Error"]["Code"] not in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
            raise

    if object_exists(s3, PATHS_KEY):
        print(f"{PATHS_KEY} already seeded")
        body = s3.get_object(Bucket=BUCKET, Key=PATHS_KEY)["Body"].read()
    else:
        print(f"Downloading {HTTPS_BASE}{PATHS_KEY}")
        body = urllib.request.urlopen(HTTPS_BASE + PATHS_KEY).read()
        s3.put_object(Bucket=BUCKET, Key=PATHS_KEY, Body=body)
        print(f"Uploaded {PATHS_KEY}")

    with gzip.open(io.BytesIO(body), "rt") as f:
        first_key = f.readline().strip()

    if object_exists(s3, first_key):
        print(f"{first_key} already seeded")
    elif os.getenv("SEED_REAL_WET") == "1":
        print(f"Streaming real file {HTTPS_BASE}{first_key} (large)...")
        with urllib.request.urlopen(HTTPS_BASE + first_key) as resp:
            s3.upload_fileobj(resp, BUCKET, first_key)
        print(f"Uploaded {first_key}")
    else:
        s3.put_object(Bucket=BUCKET, Key=first_key, Body=fake_wet_file(first_key))
        print(f"Uploaded fake {first_key}")

    print("Seeding done.")


if __name__ == "__main__":
    main()
