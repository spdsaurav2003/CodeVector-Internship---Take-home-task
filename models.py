from sqlalchemy import Column, BigInteger, String, Numeric, DateTime, Index, func
from database import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False, index=True)  # Single column index for basic searches
    price = Column(Numeric(10, 2), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)  # Single column index for general sorting
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Composite indices are critical for Keyset Pagination (Cursor Pagination)
    # The database must quickly scan in the direction of the cursor (descending by created_at, then descending by id)
    __table_args__ = (
        # Index for global pagination (newest first, tie-breaker id descending)
        Index("idx_products_created_at_id_desc", created_at.desc(), id.desc()),
        
        # Index for category-filtered pagination (seek by category, then scan descending created_at, then descending id)
        Index("idx_products_category_created_at_id_desc", category, created_at.desc(), id.desc()),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "price": float(self.price),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
