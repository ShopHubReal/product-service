"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel, Field, UUID4, field_validator
from typing import Optional, List
from decimal import Decimal
from datetime import datetime


class ProductBase(BaseModel):
    """Base schema for product data."""
    name: str = Field(..., min_length=1, max_length=255, description="Product name")
    description: Optional[str] = Field(None, description="Product description")
    price: Decimal = Field(..., gt=0, decimal_places=2, description="Product price")
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$", description="ISO currency code")
    category: Optional[str] = Field(None, max_length=100, description="Product category")
    tags: List[str] = Field(default_factory=list, description="Product tags")
    image_urls: List[str] = Field(default_factory=list, description="Product image URLs")


class ProductCreate(ProductBase):
    """Schema for creating a new product."""
    designer_id: UUID4 = Field(..., description="Designer who owns this product")


class ProductUpdate(BaseModel):
    """Schema for updating an existing product."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    price: Optional[Decimal] = Field(None, gt=0, decimal_places=2)
    category: Optional[str] = Field(None, max_length=100)
    tags: Optional[List[str]] = None
    image_urls: Optional[List[str]] = None
    status: Optional[str] = Field(None, pattern="^(active|draft|archived)$")


class ProductResponse(ProductBase):
    """Schema for product response."""
    id: UUID4
    designer_id: UUID4
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProductListResponse(BaseModel):
    """Schema for paginated product list."""
    total: int
    page: int
    per_page: int
    products: List[ProductResponse]


# Variant Schemas
class VariantBase(BaseModel):
    """Base schema for product variant."""
    variant_name: str = Field(..., min_length=1, max_length=100, description="Variant name (e.g., 'Small/Red')")
    sku: str = Field(..., min_length=1, max_length=100, description="Stock keeping unit")
    price_adjustment: Decimal = Field(default=0, decimal_places=2, description="Additional cost for variant")


class VariantCreate(VariantBase):
    """Schema for creating a variant."""
    pass


class VariantUpdate(BaseModel):
    """Schema for updating a variant."""
    variant_name: Optional[str] = Field(None, min_length=1, max_length=100)
    price_adjustment: Optional[Decimal] = Field(None, decimal_places=2)


class VariantResponse(VariantBase):
    """Schema for variant response."""
    id: UUID4
    product_id: UUID4
    created_at: datetime

    class Config:
        from_attributes = True


# Search Schema
class ProductSearchParams(BaseModel):
    """Schema for product search parameters."""
    q: Optional[str] = Field(None, description="Search query")
    category: Optional[str] = Field(None, description="Filter by category")
    min_price: Optional[Decimal] = Field(None, ge=0, description="Minimum price")
    max_price: Optional[Decimal] = Field(None, ge=0, description="Maximum price")
    designer_id: Optional[UUID4] = Field(None, description="Filter by designer")
    status: Optional[str] = Field(default="active", description="Filter by status")
    page: int = Field(default=1, ge=1, description="Page number")
    per_page: int = Field(default=20, ge=1, le=100, description="Items per page")

    @field_validator('max_price')
    @classmethod
    def validate_max_price(cls, v, info):
        """Ensure max_price is greater than min_price if both are provided."""
        if v is not None and info.data.get('min_price') is not None:
            if v < info.data['min_price']:
                raise ValueError('max_price must be greater than min_price')
        return v


# Stock Information (from inventory service)
class StockInfo(BaseModel):
    """Schema for stock information from inventory service."""
    product_id: UUID4
    variant_id: Optional[UUID4] = None
    quantity: int
    reserved: int
    available: int


# Event Schemas
class ProductEvent(BaseModel):
    """Schema for product events published to RabbitMQ."""
    event_type: str  # product.created, product.updated, product.deleted
    product_id: UUID4
    designer_id: UUID4
    timestamp: datetime
    changes: Optional[dict] = None  # For updated events


# Health Check
class HealthResponse(BaseModel):
    """Schema for health check response."""
    status: str
    service: str
    version: str
    timestamp: datetime
    database: str
    rabbitmq: str
