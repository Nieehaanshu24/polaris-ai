from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
import aiosqlite
import logging

from routers.screen import router as screen_router
from routers.copilot import router as copilot_router
from routers.report import router as report_router
from routers.system import router as system_router
from routers.auth import router as auth_router
from routers.history import router as history_router
from routers.ingest import router as ingest_router
from core.config import config
from db.database import engine, Base

# --- Logging Setup ---
import json
class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_obj = {"timestamp": self.formatTime(record, self.datefmt), "level": record.levelname, "message": record.getMessage()}
        if record.exc_info: log_obj["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_obj)

logger = logging.getLogger("Polaris")
logger.setLevel(logging.INFO)
ch = logging.StreamHandler()
ch.setFormatter(JSONFormatter())
logger.addHandler(ch)

# --- App Init ---
app = FastAPI(title="Polaris API", description="Production AI Recruiting Platform")

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = os.environ.get('DB_PATH', 'cache.db')

@app.on_event("startup")
async def startup_db():
    logger.info("Polaris API starting up...")
    config.validate_startup()
    
    # 1. SQLAlchemy database creation
    logger.info("Initializing relational database tables...")
    Base.metadata.create_all(bind=engine)
    
    # 2. Legacy sqlite cache creation for screen caching
    if not os.path.exists(os.path.dirname(DB_PATH)) and os.path.dirname(DB_PATH):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    async with aiosqlite.connect(DB_PATH, timeout=30.0) as db:
        await db.execute('''PRAGMA journal_mode=WAL;''')
        await db.execute('''CREATE TABLE IF NOT EXISTS ai_cache (hash TEXT PRIMARY KEY, response TEXT)''')
        await db.commit()
    logger.info("Database initialization complete.")

# --- Router Aggregation ---
app.include_router(screen_router)
app.include_router(copilot_router)
app.include_router(report_router)
app.include_router(system_router)
app.include_router(auth_router)
app.include_router(history_router)
app.include_router(ingest_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
