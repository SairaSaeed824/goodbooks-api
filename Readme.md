

---

```markdown
#  GoodBooks API (FastAPI + MongoDB)

This project is a **RESTful API** for the [GoodBooks dataset](https://github.com/zygmuntz/goodbooks-10k) implemented in **FastAPI** with **MongoDB**.  
It supports browsing books, searching with filters, listing tags, and managing user ratings.

---

## 🚀 Features

- **Books**
  - List all books with filters, search, and sorting
  - Get details of a single book
  - Get all tags for a book
  - Get books by a specific author
  - Ratings summary with histogram (1–5 stars)
  - To-read list for a user

- **Tags**
  - List tags with usage counts (pagination supported)

- **Ratings**
  - Create or update a rating (protected with API Key)

- **Middleware**
  - JSONL structured request logging (`logs/requests.jsonl`)
  - CORS support

---

## 📂 Project Structure

```

goodbooks-api/
│── app/
│   ├── main.py          # FastAPI app entry point
│   ├── db.py            # MongoDB connection
│   └── routers/
│       ├── books.py     # Books endpoints
│       ├── ratings.py   # Ratings endpoints
│       └── tags.py      # Tags endpoints
│
│── tests/               # pytest-based tests
│── logs/                # request logs written as JSONL
│── .env                 # environment variables
│── requirements.txt     # Python dependencies
│── README.md            # this file
│── Dockerfile           # for containerization
│── docker-compose.yml   # for local setup with MongoDB

````

---

## ⚙️ Setup Instructions

### 1. Clone repository

```bash
git clone https://github.com/your-username/goodbooks-api.git
cd goodbooks-api
````

### 2. Create & activate virtual environment

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/Mac
.venv\Scripts\activate      # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure `.env`

Create a `.env` file in the root:

```env
MONGO_URI=mongodb://localhost:27017
DB_NAME=goodbooks
API_KEY=secret123
```

### 5. Run FastAPI server

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Visit Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 🐳 Docker Setup

With Docker + Docker Compose:

```bash
docker-compose up --build
```

This will start both **MongoDB** and the **FastAPI API**.

---

## 🔑 Authentication

* Only the **`POST /ratings`** endpoint requires authentication.
* Send your API key in the request header:

```
x-api-key: secret123
```

(Replace `secret123` with your value from `.env`.)

---

## 📖 Example Endpoints

### List books (search + pagination)

```
GET /books?q=tolkien&min_avg=4.0&sort=avg&page=1&page_size=5
```

### Get single book

```
GET /books/1
```

### Get tags for a book

```
GET /books/1/tags
```

### Get books by author

```
GET /books/by-author/Rowling
```

### Ratings summary

```
GET /books/1/ratings/summary
```

### User’s to-read list

```
GET /books/users/42/to-read
```

### Create/update a rating (API Key required)

```
POST /ratings
Headers: { "x-api-key": "secret123" }
Body:
{
  "user_id": 42,
  "book_id": 1,
  "rating": 5
}
```

### List tags

```
GET /tags?page=1&page_size=10
```

---

## 🧪 Testing

Run all tests with:

```bash
pytest -q
```

---

## 📜 Logging

All requests are logged in **`logs/requests.jsonl`** as JSON lines with fields:

* `route`, `params`, `status`, `latency_ms`, `client_ip`, `ts`

Example:

```json
{"route": "/books", "params": {"q": "tolkien"}, "status": 200, "latency_ms": 12, "client_ip": "127.0.0.1", "
```
