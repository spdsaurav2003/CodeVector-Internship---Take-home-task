import base64
import os
from datetime import datetime, timezone
from typing import Optional, List
from fastapi import FastAPI, Depends, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import select, tuple_, func
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Product

app = FastAPI(
    title="High-Performance Keyset-Pagination Products API",
    description="FastAPI + PostgreSQL solution demonstrating optimized cursor-based pagination for 200,000 products.",
    version="1.0.0"
)

# Enable CORS for local testing and cross-origin frontend integrations
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Helper function to encode keyset values into a cursor
def encode_cursor(dt: datetime, record_id: int) -> str:
    # Use ISO format to preserve milliseconds and timezone offsets
    dt_str = dt.isoformat()
    raw_cursor = f"{dt_str},{record_id}"
    return base64.b64encode(raw_cursor.encode("utf-8")).decode("utf-8")

# Helper function to decode keyset values from a cursor
def decode_cursor(cursor_str: str) -> tuple[datetime, int]:
    try:
        decoded_bytes = base64.b64decode(cursor_str.encode("utf-8"))
        decoded_str = decoded_bytes.decode("utf-8")
        dt_str, id_str = decoded_str.split(",", 1)
        
        # Parse ISO datetime
        dt = datetime.fromisoformat(dt_str)
        # Ensure it has timezone info (fallback to UTC if missing)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
            
        record_id = int(id_str)
        return dt, record_id
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid cursor parameter format. Must be base64-encoded ISO8601 timestamp and integer ID."
        )

# Pydantic schemas for response validation
class ProductResponse(BaseModel):
    id: int
    name: str
    category: str
    price: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class PaginatedProductsResponse(BaseModel):
    items: List[ProductResponse]
    next_cursor: Optional[str]
    has_more: bool

# Root endpoint serving the frontend index.html
@app.get("/", include_in_schema=False)
async def serve_frontend():
    file_path = os.path.join(os.path.dirname(__file__), "index.html")
    if os.path.exists(file_path):
        return FileResponse(file_path)
    raise HTTPException(status_code=404, detail="index.html not found")

# Core Endpoint: Fetch products with Keyset Pagination and Category Filter
@app.get("/products", response_model=PaginatedProductsResponse)
async def get_products(
    limit: int = Query(default=20, ge=1, le=100, description="Number of items to return"),
    category: Optional[str] = Query(default=None, description="Filter products by category name"),
    cursor: Optional[str] = Query(default=None, description="Cursor for keyset pagination"),
    db: AsyncSession = Depends(get_db)
):
    # Construct base query
    # Selecting Product models
    stmt = select(Product)
    
    # 1. Apply category filtering if specified
    if category:
        stmt = stmt.where(Product.category == category)
        
    # 2. Apply Keyset (Cursor) comparison
    # Concept: (created_at, id) < (cursor_timestamp, cursor_id)
    # This retrieves items strictly older than the cursor coordinates.
    if cursor:
        cursor_timestamp, cursor_id = decode_cursor(cursor)
        stmt = stmt.where(
            tuple_(Product.created_at, Product.id) < tuple_(cursor_timestamp, cursor_id)
        )
        
    # 3. Apply sorting (Newest first, descending ID as tie-breaker)
    # And limit is (limit + 1) to determine has_more
    stmt = stmt.order_by(Product.created_at.desc(), Product.id.desc()).limit(limit + 1)
    
    # Execute query
    result = await db.execute(stmt)
    products = result.scalars().all()
    
    # Determine pagination variables
    has_more = len(products) > limit
    returned_products = products[:limit]
    
    next_cursor = None
    if has_more and returned_products:
        # Get the keyset of the last returned product to form the next cursor
        last_product = returned_products[-1]
        next_cursor = encode_cursor(last_product.created_at, last_product.id)
        
    # Format and return response
    return {
        "items": [ProductResponse.model_validate(p) for p in returned_products],
        "next_cursor": next_cursor,
        "has_more": has_more
    }

# Supporting Endpoint: Retrieve all distinct categories for frontend dropdown
@app.get("/categories", response_model=List[str])
async def get_categories(db: AsyncSession = Depends(get_db)):
    # With idx_products_category_created_at_id_desc, this distinct query 
    # uses a very fast Index-Only Scan or HashAggregate in PostgreSQL
    stmt = select(Product.category).distinct().order_by(Product.category)
    result = await db.execute(stmt)
    categories = result.scalars().all()
    return categories
