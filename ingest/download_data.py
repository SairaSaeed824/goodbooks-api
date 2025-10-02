# ingest/download_data.py
import os
import requests

FILES = {
    "books.csv": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/books.csv",
    "ratings.csv": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/ratings.csv",
    "tags.csv": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/tags.csv",
    "book_tags.csv": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/book_tags.csv",
    "to_read.csv": "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/to_read.csv",
}

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(DATA_DIR, exist_ok=True)

def download_file(name, url):
    path = os.path.join(DATA_DIR, name)
    if os.path.exists(path):
        print(f"✅ {name} already exists, skipping")
        return
    print(f"⬇️ Downloading {name}...")
    response = requests.get(url, stream=True)
    response.raise_for_status()
    with open(path, "wb") as f:
        for chunk in response.iter_content(1024 * 1024):
            if chunk:
                f.write(chunk)
    print(f"✅ Saved {name} to {path}")

if __name__ == "__main__":
    for fname, url in FILES.items():
        download_file(fname, url)
