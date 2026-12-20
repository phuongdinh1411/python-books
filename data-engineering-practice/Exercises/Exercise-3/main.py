import gzip
import io
import os

import boto3

BUCKET = "commoncrawl"
PATHS_KEY = "crawl-data/CC-MAIN-2022-05/wet.paths.gz"

os.environ["S3_ENDPOINT_URL"] = "http://minio:9000"
os.environ["AWS_ACCESS_KEY_ID"] = "minioadmin"
os.environ["AWS_SECRET_ACCESS_KEY"] = "minioadmin"
os.environ["AWS_DEFAULT_REGION"] = "http://minio:9000"


def get_s3_client():
  # S3_ENDPOINT_URL points at local MinIO; when unset, boto3 talks to real AWS.
  return boto3.client("s3", endpoint_url=os.getenv("S3_ENDPOINT_URL"))


def get_first_key(s3, bucket, key):
  """Download a .gz object into memory (not disk) and return its first line."""
  buffer = io.BytesIO()
  s3.download_fileobj(bucket, key, buffer)
  buffer.seek(0)
  with gzip.open(buffer, "rt", encoding="utf-8") as f:
    return f.readline().strip()


def stream_lines(s3, bucket, key):
  """Yield decompressed lines from a .gz object without loading it all into memory."""
  body = s3.get_object(Bucket=bucket, Key=key)["Body"]  # botocore StreamingBody
  with gzip.GzipFile(fileobj=body) as gz:
    for raw_line in io.TextIOWrapper(gz, encoding="utf-8", errors="replace"):
      yield raw_line.rstrip("\n")


def main():
  s3 = get_s3_client()

  first_key = get_first_key(s3, BUCKET, PATHS_KEY)
  print(f"First URI: {first_key}")

  for line in stream_lines(s3, BUCKET, first_key):
    print(line)


if __name__ == "__main__":
  main()
