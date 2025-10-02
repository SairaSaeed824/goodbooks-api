# mongo_check.py
from pymongo import MongoClient

c = MongoClient("mongodb://localhost:27017")
db = c["goodbooks"]

print("collections:", db.list_collection_names())
print("books:", db.books.count_documents({}))
print("ratings:", db.ratings.count_documents({}))
print("tags:", db.tags.count_documents({}))
print("book_tags:", db.book_tags.count_documents({}))
print("to_read:", db.to_read.count_documents({}))
