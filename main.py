from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import clickhouse_connect
import os
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

# Load environment variables from .env
load_dotenv()




# Initialize ClickHouse client
client = clickhouse_connect.get_client(
    host=os.getenv("CLICKHOUSE_HOST"),
    user=os.getenv("CLICKHOUSE_USER"),
    password=os.getenv("CLICKHOUSE_PASSWORD"),
    secure=os.getenv("CLICKHOUSE_SECURE") == "True"
)

# Create table if it doesn't exist
client.command("""
CREATE TABLE IF NOT EXISTS web_analytics (
    session_id String,
    page_url String,
    event_type String,
    element_id String,
    scroll_depth Int32,
    timestamp DateTime
) ENGINE = MergeTree()
ORDER BY timestamp
""")

# Pydantic model for analytics events
class AnalyticsEvent(BaseModel):
    session_id: str
    page_url: str
    event_type: str   # page_view, click, scroll
    element_id: Optional[str] = None
    scroll_depth: Optional[int] = None
    timestamp: str

# Initialize FastAPI app
app = FastAPI()

# Allow frontend origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or ["http://localhost:8080"] for stricter rules
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Analytics microservice is running"}

@app.post("/track")
async def track_event(event: AnalyticsEvent):
    """
    Endpoint to capture analytics events and store them in ClickHouse
    """
    # Convert timestamp string to datetime
    try:
        ts = datetime.fromisoformat(event.timestamp)
    except ValueError:
        ts = datetime.utcnow()  # fallback to current UTC if parsing fails

    # Prepare row data (replace None with default values)
    row = [
        event.session_id,
        event.page_url,
        event.event_type,
        event.element_id or "",   # empty string if None
        event.scroll_depth or 0,  # 0 if None
        ts
    ]

    # Insert into ClickHouse
    client.insert("web_analytics", [row])

    return {"status": "success"}
