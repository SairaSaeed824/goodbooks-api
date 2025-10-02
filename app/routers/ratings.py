# app/routers/ratings.py
from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from app.db import db

router = APIRouter(prefix="/ratings", tags=["ratings"])

class RatingIn(BaseModel):
    user_id: int
    book_id: int
    rating: int = Field(..., ge=1, le=5)

# simple dependency for API key - main.py will provide require_api_key and add to app.state
def require_key(request: Request):
    key = request.headers.get("x-api-key")
    required = request.app.state.api_key if hasattr(request.app.state, "api_key") else None
    if key != required:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid api key")

@router.post("", summary="Create or update a rating", dependencies=[Depends(require_key)])
def upsert_rating(r: RatingIn):
    # upsert by (user_id, book_id)
    res = db.ratings.update_one({"user_id": r.user_id, "book_id": r.book_id}, {"$set": r.dict()}, upsert=True)
    if res.upserted_id:
        return {"created": True, "matched": res.matched_count}
    else:
        return {"created": False, "matched": res.matched_count, "modified": res.modified_count}
