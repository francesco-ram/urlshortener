from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import RedirectResponse, JSONResponse
from pydantic import BaseModel, HttpUrl
from sqlalchemy import create_engine, Column, Integer, String, DateTime, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import hashlib
import os
import redis
from typing import Optional
import time

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://urluser:urlpass@db:3306/urlshortener")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Redis setup for caching
redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

# Models
class URL(Base):
    __tablename__ = "urls"
    
    id = Column(Integer, primary_key=True, index=True)
    original_url = Column(String(2048), nullable=False)
    short_code = Column(String(10), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    click_count = Column(Integer, default=0)

class Analytics(Base):
    __tablename__ = "analytics"
    
    id = Column(Integer, primary_key=True, index=True)
    short_code = Column(String(10), index=True, nullable=False)
    clicked_at = Column(DateTime, default=datetime.utcnow)
    ip_address = Column(String(45))
    user_agent = Column(String(512))

# Create tables
Base.metadata.create_all(bind=engine)

# Pydantic models
class URLCreate(BaseModel):
    url: HttpUrl
    custom_code: Optional[str] = None

class URLResponse(BaseModel):
    original_url: str
    short_url: str
    short_code: str
    created_at: datetime
    click_count: int

class AnalyticsResponse(BaseModel):
    short_code: str
    total_clicks: int
    recent_clicks: list

# FastAPI app
app = FastAPI(title="URL Shortener Service")

# Rate limiting decorator
rate_limit_store = {}

def rate_limit(max_requests: int = 10, window: int = 60):
    def decorator(func):
        async def wrapper(request: Request, *args, **kwargs):
            client_ip = request.client.host
            current_time = time.time()
            
            if client_ip not in rate_limit_store:
                rate_limit_store[client_ip] = []
            
            # Clean old requests
            rate_limit_store[client_ip] = [
                req_time for req_time in rate_limit_store[client_ip]
                if current_time - req_time < window
            ]
            
            if len(rate_limit_store[client_ip]) >= max_requests:
                return JSONResponse(
                    status_code=429,
                    content={"error": "Rate limit exceeded. Try again later."}
                )
            
            rate_limit_store[client_ip].append(current_time)
            return await func(request, *args, **kwargs)
        return wrapper
    return decorator

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def generate_short_code(url: str, custom_code: Optional[str] = None) -> str:
    if custom_code:
        return custom_code
    hash_object = hashlib.md5(url.encode())
    return hash_object.hexdigest()[:8]

@app.get("/")
async def root():
    return {
        "message": "URL Shortener API",
        "endpoints": {
            "POST /shorten": "Create shortened URL",
            "GET /{short_code}": "Redirect to original URL",
            "GET /api/stats/{short_code}": "Get analytics for URL"
        }
    }

@app.post("/shorten", response_model=URLResponse)
@rate_limit(max_requests=20, window=60)
async def shorten_url(request: Request, url_data: URLCreate, db: Session = Depends(get_db)):
    original_url = str(url_data.url)
    
    # Check if URL already exists
    existing = db.query(URL).filter(URL.original_url == original_url).first()
    if existing:
        return URLResponse(
            original_url=existing.original_url,
            short_url=f"http://localhost:8000/{existing.short_code}",
            short_code=existing.short_code,
            created_at=existing.created_at,
            click_count=existing.click_count
        )
    
    # Generate short code
    short_code = generate_short_code(original_url, url_data.custom_code)
    
    # Check if custom code already exists
    if db.query(URL).filter(URL.short_code == short_code).first():
        raise HTTPException(status_code=400, detail="Custom code already exists")
    
    # Create new URL entry
    new_url = URL(original_url=original_url, short_code=short_code)
    db.add(new_url)
    db.commit()
    db.refresh(new_url)
    
    # Cache in Redis
    redis_client.setex(f"url:{short_code}", 3600, original_url)
    
    return URLResponse(
        original_url=new_url.original_url,
        short_url=f"http://localhost:8000/{new_url.short_code}",
        short_code=new_url.short_code,
        created_at=new_url.created_at,
        click_count=new_url.click_count
    )

@app.get("/{short_code}")
async def redirect_url(short_code: str, request: Request, db: Session = Depends(get_db)):
    # Try cache first
    cached_url = redis_client.get(f"url:{short_code}")
    if cached_url:
        original_url = cached_url
    else:
        # Query database
        url_entry = db.query(URL).filter(URL.short_code == short_code).first()
        if not url_entry:
            raise HTTPException(status_code=404, detail="URL not found")
        original_url = url_entry.original_url
        
        # Cache for future requests
        redis_client.setex(f"url:{short_code}", 3600, original_url)
    
    # Update click count
    db.query(URL).filter(URL.short_code == short_code).update(
        {URL.click_count: URL.click_count + 1}
    )
    
    # Log analytics
    analytics_entry = Analytics(
        short_code=short_code,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent", "")[:512]
    )
    db.add(analytics_entry)
    db.commit()
    
    return RedirectResponse(url=original_url, status_code=307)

@app.get("/api/stats/{short_code}")
async def get_stats(short_code: str, db: Session = Depends(get_db)):
    url_entry = db.query(URL).filter(URL.short_code == short_code).first()
    if not url_entry:
        raise HTTPException(status_code=404, detail="URL not found")
    
    # Get recent clicks
    recent_clicks = db.query(Analytics).filter(
        Analytics.short_code == short_code
    ).order_by(Analytics.clicked_at.desc()).limit(10).all()
    
    return {
        "short_code": short_code,
        "original_url": url_entry.original_url,
        "total_clicks": url_entry.click_count,
        "created_at": url_entry.created_at,
        "recent_clicks": [
            {
                "clicked_at": click.clicked_at,
                "ip_address": click.ip_address
            }
            for click in recent_clicks
        ]
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
