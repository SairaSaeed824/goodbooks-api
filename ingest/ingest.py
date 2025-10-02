#!/usr/bin/env python3
# ingest/ingest.py
"""
Idempotent CSV -> MongoDB ingestion for GoodBooks sample.
Usage:
  python ingest/ingest.py          # uses CSV sample URLs and downloads to ingest/data/
  python ingest/ingest.py --full   # if you manually placed full CSVs in ingest/data/
Environment:
  MONGO_URI, DB_NAME, CHUNK_SIZE can be set in .env
"""

import os
import argparse
import time
import math
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne
import pandas as pd
from tqdm import tqdm
import requests

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "goodbooks")
CSV_SET = os.getenv("CSV_SET", "sample")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 1000))

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)

# sample raw URLs (raw.githubusercontent.com)
CSV_URLS = {
    "books": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/samples/books.csv",
    "ratings": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/samples/ratings.csv",
    "tags": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/samples/tags.csv",
    "book_tags": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/samples/book_tags.csv",
    "to_read": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/samples/to_read.csv"
}

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

def download_if_missing(name, url, target_path):
    if os.path.exists(target_path):
        print(f"File exists: {target_path}")
        return
    print(f"Downloading {name} from {url}")
    r = requests.get(url, stream=True)
    r.raise_for_status()
    with open(target_path, "wb") as f:
        for chunk in r.iter_content(1024*1024):
            if chunk:
                f.write(chunk)
    print("Download complete:", target_path)

def read_csv(path, dtype_map=None):
    df = pd.read_csv(path)
    # convert NaN -> None
    df = df.where(pd.notnull(df), None)
    if dtype_map:
        for col, conv in dtype_map.items():
            if col in df.columns:
                def safe_convert(v):
                    if v is None: 
                        return None
                    try:
                        return conv(v)
                    except Exception:
                        # try cast from float-like strings
                        try:
                            return conv(float(v))
                        except Exception:
                            return v
                df[col] = df[col].apply(safe_convert)
    return df

def bulk_upsert(collection_name, records, id_keys, chunk_size=1000):
    if not records:
        print(f"No records for {collection_name}")
        return
    col = db[collection_name]
    total = len(records)
    ops = []
    written = 0
    for rec in records:
        filt = {k: rec[k] for k in id_keys if k in rec}
        ops.append(UpdateOne(filt, {"$set": rec}, upsert=True))
        if len(ops) >= chunk_size:
            res = col.bulk_write(ops)
            written += len(ops)
            ops = []
    if ops:
        res = col.bulk_write(ops)
        written += len(ops)
    print(f"Upserted/attempted {written} docs into {collection_name} (id keys: {id_keys})")

def ingest_sample():
    # local paths
    paths = {k: os.path.join(DATA_DIR, f"{k}.csv") for k in ["books","ratings","tags","book_tags","to_read"]}
    # download
    for name, url in CSV_URLS.items():
        download_if_missing(name, url, paths[name])

    # books
    df_books = read_csv(paths["books"], dtype_map={
        "book_id": int,
        "goodreads_book_id": lambda v: int(float(v)) if v is not None else None,
        "original_publication_year": lambda v: int(float(v)) if v is not None else None,
        "average_rating": float,
        "ratings_count": lambda v: int(float(v)) if v is not None else None
    })
    books = df_books.to_dict(orient="records")
    bulk_upsert("books", books, id_keys=["book_id"], chunk_size=CHUNK_SIZE)

    # ratings
    df_ratings = read_csv(paths["ratings"], dtype_map={"user_id": int, "book_id": int, "rating": int})
    ratings = df_ratings.to_dict(orient="records")
    bulk_upsert("ratings", ratings, id_keys=["user_id","book_id"], chunk_size=CHUNK_SIZE)

    # tags
    df_tags = read_csv(paths["tags"], dtype_map={"tag_id": int})
    tags = df_tags.to_dict(orient="records")
    bulk_upsert("tags", tags, id_keys=["tag_id"], chunk_size=CHUNK_SIZE)

    # book_tags
    df_book_tags = read_csv(paths["book_tags"], dtype_map={"goodreads_book_id": int, "tag_id": int, "count": int})
    book_tags = df_book_tags.to_dict(orient="records")
    bulk_upsert("book_tags", book_tags, id_keys=["goodreads_book_id","tag_id"], chunk_size=CHUNK_SIZE)

    # to_read
    df_to_read = read_csv(paths["to_read"], dtype_map={"user_id": int, "book_id": int})
    to_read = df_to_read.to_dict(orient="records")
    bulk_upsert("to_read", to_read, id_keys=["user_id","book_id"], chunk_size=CHUNK_SIZE)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="Use full CSVs (put them in ingest/data/ with same filenames)")
    args = parser.parse_args()

    start = time.time()
    if args.full:
        print("Assuming full CSVs are present in ingest/data/")
    else:
        print("Ingesting sample CSVs (will download if missing).")
    ingest_sample()
    print("Ingest finished in %.2f sec" % (time.time() - start))

if __name__ == "__main__":
    main()
