#!/usr/bin/env python3
# ingest/create_indexes.py
from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "goodbooks")

c = MongoClient(MONGO_URI)
db = c[DB_NAME]

def create_indexes():
    print("Creating indexes...")

    # books
    db.books.create_index([("book_id", 1)], unique=True)
    try:
        db.books.create_index([("title", "text"), ("authors", "text")], name="text_title_authors")
    except Exception as e:
        print("Text index may already exist:", e)
    db.books.create_index([("average_rating", -1)])
    db.books.create_index([("goodreads_book_id", 1)])

    # ratings
    db.ratings.create_index([("user_id", 1), ("book_id", 1)], unique=True)
    db.ratings.create_index([("book_id", 1)])

    # tags
    db.tags.create_index([("tag_id", 1)], unique=True)
    db.tags.create_index([("tag_name", 1)])

    # book_tags
    db.book_tags.create_index([("tag_id", 1)])
    db.book_tags.create_index([("goodreads_book_id", 1)])

    # to_read
    db.to_read.create_index([("user_id", 1), ("book_id", 1)], unique=True)

    print("Indexes created/ensured.")

if __name__ == "__main__":
    create_indexes()
