# app/main.py
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os, time, json
from datetime import datetime

load_dotenv()

API_KEY = os.getenv("API_KEY", "dev-key")

app = FastAPI(title="GoodBooks API (routers)")

# attach api key in app.state so routers can use it in dependency
app.state.api_key = API_KEY

# include CORS if needed (optional)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# logging JSONL middleware
LOG_PATH = os.path.join(os.path.dirname(__file__), "..", "logs", "requests.jsonl")
os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    t0 = time.time()
    response = await call_next(request)
    latency_ms = int((time.time() - t0) * 1000)
    log = {
        "route": request.url.path,
        "params": dict(request.query_params),
        "status": getattr(response, "status_code", None),
        "latency_ms": latency_ms,
        "client_ip": request.client.host if request.client else None,
        "ts": datetime.utcnow().isoformat()
    }
    try:
        with open(LOG_PATH, "a") as f:
            f.write(json.dumps(log) + "\n")
    except Exception:
        pass
    return response

# include routers
from app.routers import books, ratings, tags
app.include_router(books.router)
app.include_router(ratings.router)
app.include_router(tags.router)
