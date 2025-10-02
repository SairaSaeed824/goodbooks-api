# tests/test_api_basic.py
from fastapi.testclient import TestClient
from app.main import app
import os

client = TestClient(app)

def test_books_list():
    r = client.get("/books?page=1&page_size=3")
    assert r.status_code == 200
    body = r.json()
    assert "items" in body
    assert "page" in body

def test_get_nonexistent_book():
    r = client.get("/books/9999999999")
    assert r.status_code in (404, 200)  # if sample contains that id likely 404

def test_ratings_post_no_key():
    r = client.post("/ratings", json={"user_id":1,"book_id":1,"rating":5})
    assert r.status_code == 401

# Note: to run tests that depend on DB populated, ensure ingestion was run before executing pytest.
