# CodeVector Product Catalog API

A high-performance backend allowing users to browse 200,000 products, filter by category, and paginate without duplicate or missing records when underlying data changes.

## Live Demo
* **Backend API & UI:** [Insert Render/Fly.io URL here]
* **Database:** Neon (PostgreSQL)

## Architecture & Tech Stack Choices
* **FastAPI (Python):** Chosen for its native async support, speed, and automatic data validation via Pydantic. It's perfectly suited for high-throughput data fetching.
* **PostgreSQL + SQLAlchemy 2.0:** Used `asyncpg` for non-blocking database queries.
* **Vanilla JS Frontend:** Kept the UI lightweight and dependency-free to strictly test the backend API integration.

## The Pagination Approach (Keyset / Cursor-Based)
Standard `OFFSET/LIMIT` pagination is fragile; if 50 products are added while a user is on Page 1, Page 2's offset shifts, causing the user to see duplicate items or miss items entirely. 

To solve this, I implemented **Keyset (Cursor) Pagination**. 
* The API returns a `next_cursor` (a base64 encoded string of the last item's `created_at` timestamp and `id`).
* When requesting the next page, the database simply asks for the next `LIMIT` of products `WHERE (created_at, id) < (cursor_timestamp, cursor_id)`.
* This ensures the user's view remains anchored to a specific row, rendering data mutations invisible to their current session.

## Performance Considerations
To ensure the cursor pagination and filtering are fast on 200,000 rows, the following composite indexes were added to the schema:
1. `CREATE INDEX idx_products_created_at_id_desc ON products (created_at DESC, id DESC);` (For global browsing)
2. `CREATE INDEX idx_products_category_created_at_id_desc ON products (category, created_at DESC, id DESC);` (For filtered browsing)

Additionally, the database seeding script (`seed.py`) utilizes SQLAlchemy's bulk insert functionality (`executemany` under the hood) to seed all 200,000 records in chunks, taking only seconds rather than minutes.

## AI Usage & Debugging
I used an AI coding agent to accelerate boilerplate generation and scaffolding. 
* **What it helped with:** Setting up the basic HTML/CSS dashboard, scaffolding the SQLAlchemy async models, and generating the 200k dummy records using predefined lists (avoiding slower libraries like `Faker` for bulk speed).
* **What it got wrong / Iterations:** 
  1. The AI initially struggled with Neon's connection string, passing `sslmode=require` which the `asyncpg` driver rejects. I caught this and updated the connection arguments to parse the string and pass `ssl=True` directly to the engine.
  2. The AI initially mismatched the SQLAlchemy `datetime` output with the Pydantic response schema, causing a 500 validation error. I corrected the Pydantic model to use native `datetime` types for proper ISO-8601 serialization.

## Future Improvements
Given more time, I would:
1. **Implement Redis:** Cache the initial page load (newest 20 products), as this is the most heavily hit endpoint and changes frequently.
2. **Connection Pooling:** Configure `PgBouncer` or an optimized SQLAlchemy queue pool to handle high concurrency if user traffic spikes.
