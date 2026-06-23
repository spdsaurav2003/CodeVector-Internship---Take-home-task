import asyncio
import os
import random
import time
from datetime import datetime, timedelta, timezone
from sqlalchemy import insert
from database import engine, Base
from models import Product

# Categories to assign to products
CATEGORIES = [
    "Electronics",
    "Clothing & Apparel",
    "Home & Kitchen",
    "Books & Media",
    "Sports & Outdoors",
    "Beauty & Personal Care",
    "Automotive",
    "Toys & Games",
    "Health & Wellness",
    "Tools & Home Improvement"
]

# Words to construct realistic product names quickly (much faster than Faker for 200k records)
ADJECTIVES = [
    "Wireless", "Ergonomic", "Premium", "Smart", "Ultra", "Portable", "Sleek", 
    "Eco-Friendly", "Pro", "Classic", "Mini", "Heavy-Duty", "Compact", "Luxury",
    "Rechargeable", "Automatic", "Silent", "Waterproof", "Flexible", "Multi-functional"
]

NOUNS = [
    "Mouse", "Keyboard", "Headphones", "Water Bottle", "Backpack", "Charger", 
    "Desk Lamp", "Notebook", "Sunglasses", "Watch", "Speaker", "Phone Stand",
    "Coffee Mug", "Yoga Mat", "Humidifier", "Wallet", "Socks", "T-Shirt",
    "Screwdriver Set", "Air Purifier", "Fitness Tracker", "Blender", "Cookbook"
]

TOTAL_PRODUCTS = 200_000
BATCH_SIZE = 20_000

async def seed_database():
    print("Starting database seeding...")
    start_time = time.time()
    
    # 1. Drop and recreate the tables
    print("Recreating database schema (dropping existing tables)...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    print("Database schema created successfully.")

    # 2. Generate and insert data in batches
    base_time = datetime.now(timezone.utc)
    
    total_inserted = 0
    
    # We will decrement timestamps to simulate historical data insertion.
    # To test tie-breaker logic, we will assign the EXACT same timestamp to every 3 products.
    print(f"Generating {TOTAL_PRODUCTS:,} products and performing bulk inserts in batches of {BATCH_SIZE:,}...")
    
    for batch_idx in range(TOTAL_PRODUCTS // BATCH_SIZE):
        batch_start = time.time()
        products_batch = []
        
        for i in range(BATCH_SIZE):
            global_idx = batch_idx * BATCH_SIZE + i
            
            # Name generation
            name = f"{random.choice(ADJECTIVES)} {random.choice(NOUNS)}"
            if random.random() > 0.6:
                name += f" ({random.choice(['V2', 'Pro', 'Max', 'Lite', 'Plus'])})"
                
            category = random.choice(CATEGORIES)
            price = round(random.uniform(4.99, 999.99), 2)
            
            # Subtract seconds. Divide by 3 to create identical timestamps for groups of 3 products
            time_offset = timedelta(seconds=global_idx // 3)
            created_at = base_time - time_offset
            # Set updated_at to the same time
            updated_at = created_at
            
            products_batch.append({
                "name": name,
                "category": category,
                "price": price,
                "created_at": created_at,
                "updated_at": updated_at
            })
            
        # Perform bulk insert for the batch
        async with engine.begin() as conn:
            await conn.execute(insert(Product), products_batch)
            
        total_inserted += BATCH_SIZE
        batch_duration = time.time() - batch_start
        print(f"Inserted batch {batch_idx + 1}/{TOTAL_PRODUCTS // BATCH_SIZE} ({BATCH_SIZE:,} items) in {batch_duration:.2f}s. Total: {total_inserted:,}/{TOTAL_PRODUCTS:,}")

    total_duration = time.time() - start_time
    print(f"Success! Seeded {TOTAL_PRODUCTS:,} products in {total_duration:.2f} seconds.")
    await engine.dispose()

if __name__ == "__main__":
    # Ensure correct event loop policy on Windows to prevent runtime warnings/errors
    if os.name == 'nt':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(seed_database())
