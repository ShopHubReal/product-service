"""
SQLAlchemy ORM models for products and variants.
"""
from sqlalchemy import Column, String, Numeric, DateTime, Text, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship
from database import Base
import uuid
from datetime import datetime


class Product(Base):
    """Product model representing a fashion product in the catalog."""

    __tablename__ = "products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    designer_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    price = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="USD")
    category = Column(String(100), index=True)
    tags = Column(ARRAY(Text), default=list)
    image_urls = Column(ARRAY(Text), default=list)
    status = Column(String(20), default="active", index=True)  # active, draft, archived
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Product(id={self.id}, name='{self.name}', status='{self.status}')>"


class ProductVariant(Base):
    """Product variant model for different sizes, colors, etc."""

    __tablename__ = "product_variants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    sku = Column(String(100), unique=True, nullable=False)
    variant_name = Column(String(100))  # e.g., "Small/Red", "Large/Blue"
    price_adjustment = Column(Numeric(10, 2), default=0)  # Additional cost for this variant
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product", back_populates="variants")

    def __repr__(self):
        return f"<ProductVariant(id={self.id}, sku='{self.sku}', name='{self.variant_name}')>"


# Create additional indexes
Index('idx_products_designer', Product.designer_id)
Index('idx_products_status', Product.status)
Index('idx_products_category', Product.category)
Index('idx_variants_product', ProductVariant.product_id)
