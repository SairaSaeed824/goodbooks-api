# app/routers/books.py
from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List, Dict, Any
from app.db import db

router = APIRouter(prefix="/books", tags=["books"])

def _serialize_book(doc: Dict[str, Any]) -> Dict[str, Any]:
    keys = ["book_id","goodreads_book_id","title","authors","original_publication_year",
            "average_rating","ratings_count","image_url","small_image_url"]
    return {k: doc.get(k) for k in keys if k in doc}

@router.get("/", summary="List books (search/filter/paginate)")
def list_books(
    q: Optional[str] = None,
    tag: Optional[str] = None,
    min_avg: Optional[float] = None,
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    sort: str = Query("avg", pattern="^(avg|ratings_count|year|title)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    page: int = 1,
    page_size: int = Query(20, le=100)
):
    filt: Dict[str, Any] = {}

    # full text preferred, fallback to regex; depends on text index setup
    if q:
        # if text index exists you can use {"$text": {"$search": q}}
        # fallback to case-insensitive regex on title/authors
        filt["$or"] = [
            {"title": {"$regex": q, "$options": "i"}},
            {"authors": {"$regex": q, "$options": "i"}}
        ]

    if min_avg is not None:
        filt["average_rating"] = {"$gte": float(min_avg)}

    year_clause = {}
    if year_from is not None:
        year_clause["$gte"] = year_from
    if year_to is not None:
        year_clause["$lte"] = year_to
    if year_clause:
        filt["original_publication_year"] = year_clause

    # tag filter (tag is tag_name)
    if tag:
        tag_doc = db.tags.find_one({"tag_name": {"$regex": f"^{tag}$", "$options": "i"}})
        if not tag_doc:
            return {"items": [], "page": page, "page_size": page_size, "total": 0}
        tag_id = tag_doc["tag_id"]
        # get goodreads ids
        good_ids = [d["goodreads_book_id"] for d in db.book_tags.find({"tag_id": tag_id}, {"goodreads_book_id": 1})]
        if not good_ids:
            return {"items": [], "page": page, "page_size": page_size, "total": 0}
        filt["goodreads_book_id"] = {"$in": good_ids}

    sort_map = {"avg": "average_rating", "ratings_count": "ratings_count", "year": "original_publication_year", "title": "title"}
    sort_field = sort_map.get(sort, "average_rating")
    direction = -1 if order == "desc" else 1

    total = db.books.count_documents(filt)
    cursor = db.books.find(filt, {
        "book_id": 1, "title": 1, "authors": 1, "average_rating": 1,
        "ratings_count": 1, "original_publication_year": 1
    }).sort([(sort_field, direction)]).skip((page-1)*page_size).limit(page_size)

    items = []
    for d in cursor:
        items.append({
            "book_id": d.get("book_id"),
            "title": d.get("title"),
            "authors": d.get("authors"),
            "average_rating": d.get("average_rating"),
            "ratings_count": d.get("ratings_count"),
            "original_publication_year": d.get("original_publication_year")
        })

    return {"items": items, "page": page, "page_size": page_size, "total": total}


@router.get("/{book_id}", summary="Get a book by book_id")
def get_book(book_id: int):
    doc = db.books.find_one({"book_id": int(book_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="book not found")
    return _serialize_book(doc)


@router.get("/{book_id}/tags", summary="Get tags for a book")
def book_tags(book_id: int):
    b = db.books.find_one({"book_id": int(book_id)}, {"goodreads_book_id": 1})
    if not b:
        raise HTTPException(status_code=404, detail="book not found")
    good_id = b.get("goodreads_book_id")
    pipeline = [
        {"$match": {"goodreads_book_id": good_id}},
        {"$lookup": {"from": "tags", "localField": "tag_id", "foreignField": "tag_id", "as": "tag"}},
        {"$unwind": "$tag"},
        {"$project": {"_id": 0, "tag_id": "$tag.tag_id", "tag_name": "$tag.tag_name", "count": "$count"}}
    ]
    return list(db.book_tags.aggregate(pipeline))


@router.get("/by-author/{author_name}", summary="Get books by author (case-insensitive partial)")
def books_by_author(author_name: str, page: int = 1, page_size: int = Query(20, le=100)):
    pattern = {"authors": {"$regex": author_name, "$options": "i"}}
    total = db.books.count_documents(pattern)
    cursor = db.books.find(pattern, {"book_id":1,"title":1,"authors":1,"average_rating":1,"ratings_count":1,"original_publication_year":1}) \
                    .skip((page-1)*page_size).limit(page_size)
    items = []
    for d in cursor:
        items.append({
            "book_id": d.get("book_id"),
            "title": d.get("title"),
            "authors": d.get("authors"),
            "average_rating": d.get("average_rating"),
            "ratings_count": d.get("ratings_count"),
            "original_publication_year": d.get("original_publication_year")
        })
    return {"items": items, "page": page, "page_size": page_size, "total": total}


@router.get("/{book_id}/ratings/summary", summary="Ratings summary for a book")
def ratings_summary(book_id: int):
    bid = int(book_id)
    agg = list(db.ratings.aggregate([
        {"$match": {"book_id": bid}},
        {"$group": {"_id": None, "avg": {"$avg": "$rating"}, "count": {"$sum": 1}}}
    ]))
    avg = round(agg[0]["avg"], 2) if agg else None
    count = agg[0]["count"] if agg else 0

    hist_docs = list(db.ratings.aggregate([
        {"$match": {"book_id": bid}},
        {"$group": {"_id": "$rating", "count": {"$sum": 1}}}
    ]))
    histogram = {str(i): 0 for i in range(1,6)}
    for d in hist_docs:
        key = d.get("_id")
        if key is not None:
            histogram[str(key)] = d.get("count", 0)

    return {"average": avg, "count": count, "histogram": histogram}


@router.get("/users/{user_id}/to-read", summary="Get to-read list for a user")
def user_to_read(user_id: int):
    docs = list(db.to_read.find({"user_id": int(user_id)}, {"book_id":1, "_id":0}))
    book_ids = [d["book_id"] for d in docs]
    if not book_ids:
        return {"items": []}
    books = list(db.books.find({"book_id": {"$in": book_ids}}, {"book_id":1,"title":1,"authors":1,"average_rating":1}))
    items = [{"book_id": b.get("book_id"), "title": b.get("title"), "authors": b.get("authors"), "average_rating": b.get("average_rating")} for b in books]
    return {"items": items}
