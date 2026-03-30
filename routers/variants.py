"""
Product variant API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from database import get_db
from models.schemas import VariantCreate, VariantUpdate, VariantResponse
from services.product_service import ProductService
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/{product_id}/variants", response_model=List[VariantResponse])
def list_variants(
    product_id: UUID,
    db: Session = Depends(get_db)
):
    """
    List all variants for a product.
    """
    # Verify product exists
    product = ProductService.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    variants = ProductService.list_variants(db, product_id)
    return variants


@router.post("/{product_id}/variants", response_model=VariantResponse, status_code=201)
def create_variant(
    product_id: UUID,
    variant_data: VariantCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new variant for a product.
    Requires designer ownership or admin role.
    """
    variant = ProductService.create_variant(db, product_id, variant_data)
    if not variant:
        raise HTTPException(status_code=404, detail="Product not found")

    logger.info(f"Created variant for product {product_id}: {variant.id}")
    return variant


@router.put("/variants/{variant_id}", response_model=VariantResponse)
def update_variant(
    variant_id: UUID,
    variant_data: VariantUpdate,
    db: Session = Depends(get_db)
):
    """
    Update a variant.
    Requires designer ownership or admin role.
    """
    variant = ProductService.update_variant(db, variant_id, variant_data)
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")

    return variant


@router.delete("/variants/{variant_id}", status_code=204)
def delete_variant(
    variant_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Delete a variant.
    Requires designer ownership or admin role.
    """
    success = ProductService.delete_variant(db, variant_id)
    if not success:
        raise HTTPException(status_code=404, detail="Variant not found")

    return None
