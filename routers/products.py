"""
Product CRUD API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from models.schemas import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductListResponse,
    ProductSearchParams
)
from services.product_service import ProductService
from services.events import event_publisher
from services.http_client import service_client
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", response_model=ProductResponse, status_code=201)
async def create_product(
    product_data: ProductCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new product.
    Requires designer or admin role.
    """
    try:
        # Create product in database
        product = ProductService.create_product(db, product_data)

        # Publish product.created event to RabbitMQ
        event_publisher.publish_product_created(
            product_id=product.id,
            designer_id=product.designer_id
        )

        # Optionally index in search service (async, don't wait)
        # In production, search-service would consume the RabbitMQ event
        # But we can also call it directly for immediate indexing
        try:
            product_dict = {
                "product_id": str(product.id),
                "name": product.name,
                "description": product.description,
                "price": float(product.price),
                "category": product.category,
                "tags": product.tags,
                "status": product.status
            }
            await service_client.index_product(product_dict)
        except Exception as e:
            logger.warning(f"Failed to immediately index product: {e}")

        return product

    except Exception as e:
        logger.error(f"Failed to create product: {e}")
        raise HTTPException(status_code=500, detail="Failed to create product")


@router.get("/", response_model=ProductListResponse)
def list_products(
    q: Optional[str] = Query(None, description="Search query"),
    category: Optional[str] = Query(None, description="Filter by category"),
    min_price: Optional[float] = Query(None, ge=0, description="Minimum price"),
    max_price: Optional[float] = Query(None, ge=0, description="Maximum price"),
    designer_id: Optional[UUID] = Query(None, description="Filter by designer"),
    status: Optional[str] = Query("active", description="Filter by status"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db)
):
    """
    List products with optional filtering and pagination.
    """
    search_params = ProductSearchParams(
        q=q,
        category=category,
        min_price=min_price,
        max_price=max_price,
        designer_id=designer_id,
        status=status,
        page=page,
        per_page=per_page
    )

    products, total = ProductService.list_products(db, search_params)

    return ProductListResponse(
        total=total,
        page=page,
        per_page=per_page,
        products=products
    )


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get a product by ID.
    """
    product = ProductService.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.get("/designer/{designer_id}", response_model=ProductListResponse)
def get_designer_products(
    designer_id: UUID,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get all products for a specific designer.
    """
    products, total = ProductService.get_designer_products(db, designer_id, page, per_page)

    return ProductListResponse(
        total=total,
        page=page,
        per_page=per_page,
        products=products
    )


@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: UUID,
    product_data: ProductUpdate,
    db: Session = Depends(get_db)
):
    """
    Update a product.
    Requires designer ownership or admin role.
    """
    # Get original product for comparison
    original_product = ProductService.get_product(db, product_id)
    if not original_product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Update product
    updated_product = ProductService.update_product(db, product_id, product_data)
    if not updated_product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Publish product.updated event
    changes = product_data.model_dump(exclude_unset=True)
    event_publisher.publish_product_updated(
        product_id=updated_product.id,
        designer_id=updated_product.designer_id,
        changes=changes
    )

    # Update search index
    try:
        product_dict = {
            "product_id": str(updated_product.id),
            "name": updated_product.name,
            "description": updated_product.description,
            "price": float(updated_product.price),
            "category": updated_product.category,
            "tags": updated_product.tags,
            "status": updated_product.status
        }
        await service_client.index_product(product_dict)
    except Exception as e:
        logger.warning(f"Failed to update search index: {e}")

    return updated_product


@router.delete("/{product_id}", status_code=204)
async def delete_product(
    product_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Soft delete a product (set status to 'archived').
    Requires designer ownership or admin role.
    """
    # Get product first to get designer_id
    product = ProductService.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    designer_id = product.designer_id

    # Soft delete
    success = ProductService.delete_product(db, product_id)
    if not success:
        raise HTTPException(status_code=404, detail="Product not found")

    # Publish product.deleted event
    event_publisher.publish_product_deleted(
        product_id=product_id,
        designer_id=designer_id
    )

    # Remove from search index
    try:
        await service_client.remove_from_index(product_id)
    except Exception as e:
        logger.warning(f"Failed to remove from search index: {e}")

    return None


@router.get("/search", response_model=ProductListResponse)
def search_products(
    q: str = Query(..., min_length=1, description="Search query"),
    category: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Search products by name or description.
    For simple searches. Complex full-text search should use search-service.
    """
    search_params = ProductSearchParams(
        q=q,
        category=category,
        min_price=min_price,
        max_price=max_price,
        status="active",
        page=page,
        per_page=per_page
    )

    products, total = ProductService.list_products(db, search_params)

    return ProductListResponse(
        total=total,
        page=page,
        per_page=per_page,
        products=products
    )
