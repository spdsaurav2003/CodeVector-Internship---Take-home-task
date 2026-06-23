import os
from typing import AsyncGenerator
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base

# Load environment variables from .env file
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/products_db")

# Automatically handle standard database URLs (e.g. postgres:// from Neon/Supabase)
# and convert them to asyncpg protocol
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
elif DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+asyncpg://", 1)

# Handle SSL mode query parameters for asyncpg (which doesn't accept sslmode as a direct keyword)
connect_args = {}
if "sslmode" in DATABASE_URL or "ssl=" in DATABASE_URL:
    connect_args["ssl"] = True
    if "?" in DATABASE_URL:
        base_url, query = DATABASE_URL.split("?", 1)
        params = [p for p in query.split("&") if not p.startswith("sslmode=") and not p.startswith("ssl=")]
        if params:
            DATABASE_URL = base_url + "?" + "&".join(params)
        else:
            DATABASE_URL = base_url

# Configure the async SQLAlchemy engine
# pool_pre_ping=True prevents connection failures after long periods of inactivity
engine = create_async_engine(
    DATABASE_URL,
    echo=False,  # Set to True for SQL logging in development
    pool_pre_ping=True,
    pool_recycle=3600,
    connect_args=connect_args
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Base class for models
Base = declarative_base()

# FastAPI dependency to yield database sessions
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
