# app/routers/tags.py
from fastapi import APIRouter, Query
from typing import List, Dict, Any
from app.db import db

router = APIRouter(prefix="/tags", tags=["tags"])

@router.get("", summary="List tags with book counts")
def list_tags(page: int = 1, page_size: int = Query(20, le=100)):
    pipeline = [
        {"$group": {"_id": "$tag_id", "uses": {"$sum": "$count"}}},
        {"$sort": {"uses": -1}},
        {"$lookup": {"from":"tags", "localField":"_id", "foreignField":"tag_id", "as":"tag"}},
        {"$unwind":"$tag"},
        {"$project": {"tag_id":"$_id", "tag_name":"$tag.tag_name", "uses":1, "_id":0}}
    ]
    all_tags = list(db.book_tags.aggregate(pipeline))
    total = len(all_tags)
    start = (page-1)*page_size
    items = all_tags[start:start+page_size]
    return {"items": items, "page": page, "page_size": page_size, "total": total}
