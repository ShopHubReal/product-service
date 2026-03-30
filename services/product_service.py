"""
Business logic for product operations.
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_
from models.database import Product, ProductVariant
from models.schemas import ProductCreate, ProductUpdate, VariantCreate, VariantUpdate, ProductSearchParams
from typing import List, Optional, Tuple
from uuid import UUID
import logging

logger = logging.getLogger(__name__)


class ProductService:
    """Service class for product business logic."""

    @staticmethod
    def create_product(db: Session, product_data: ProductCreate) -> Product:
        """Create a new product."""
        product = Product(
            designer_id=product_data.designer_id,
            name=product_data.name,
            description=product_data.description,
            price=product_data.price,
            currency=product_data.currency,
            category=product_data.category,
            tags=product_data.tags,
            image_urls=product_data.image_urls,
            status="active"
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        logger.info(f"Created product: {product.id} - {product.name}")
        return product

    @staticmethod
    def get_product(db: Session, product_id: UUID) -> Optional[Product]:
        """Get a product by ID."""
        return db.query(Product).filter(Product.id == product_id).first()

    @staticmethod
    def list_products(db: Session, search_params: ProductSearchParams) -> Tuple[List[Product], int]:
        """
        List products with filtering and pagination.
        Returns (products, total_count).
        """
        query = db.query(Product)

        # Apply filters
        if search_params.status:
            query = query.filter(Product.status == search_params.status)

        if search_params.category:
            query = query.filter(Product.category == search_params.category)

        if search_params.designer_id:
            query = query.filter(Product.designer_id == search_params.designer_id)

        if search_params.min_price is not None:
            query = query.filter(Product.price >= search_params.min_price)

        if search_params.max_price is not None:
            query = query.filter(Product.price <= search_params.max_price)

        if search_params.q:
            # Simple text search (for complex search, delegate to search-service)
            search_term = f"%{search_params.q}%"
            query = query.filter(
                Product.name.ilike(search_term) | Product.description.ilike(search_term)
            )

        # Get total count before pagination
        total = query.count()

        # Apply pagination
        offset = (search_params.page - 1) * search_params.per_page
        products = query.order_by(Product.created_at.desc()).offset(offset).limit(search_params.per_page).all()

        return products, total

    @staticmethod
    def get_designer_products(db: Session, designer_id: UUID, page: int = 1, per_page: int = 20) -> Tuple[List[Product], int]:
        """Get all products for a specific designer."""
        query = db.query(Product).filter(Product.designer_id == designer_id)
        total = query.count()

        offset = (page - 1) * per_page
        products = query.order_by(Product.created_at.desc()).offset(offset).limit(per_page).all()

        return products, total

    @staticmethod
    def update_product(db: Session, product_id: UUID, product_data: ProductUpdate) -> Optional[Product]:
        """Update an existing product."""
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return None

        # Update only provided fields
        update_data = product_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(product, field, value)

        db.commit()
        db.refresh(product)
        logger.info(f"Updated product: {product.id} - {product.name}")
        return product

    @staticmethod
    def delete_product(db: Session, product_id: UUID) -> bool:
        """
        Soft delete a product by setting status to 'archived'.
        Returns True if successful, False if product not found.
        """
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return False

        product.status = "archived"
        db.commit()
        logger.info(f"Archived product: {product.id} - {product.name}")
        return True

    @staticmethod
    def create_variant(db: Session, product_id: UUID, variant_data: VariantCreate) -> Optional[ProductVariant]:
        """Create a new product variant."""
        # Check if product exists
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return None

        variant = ProductVariant(
            product_id=product_id,
            sku=variant_data.sku,
            variant_name=variant_data.variant_name,
            price_adjustment=variant_data.price_adjustment
        )
        db.add(variant)
        db.commit()
        db.refresh(variant)
        logger.info(f"Created variant: {variant.id} - {variant.sku}")
        return variant

    @staticmethod
    def get_variant(db: Session, variant_id: UUID) -> Optional[ProductVariant]:
        """Get a variant by ID."""
        return db.query(ProductVariant).filter(ProductVariant.id == variant_id).first()

    @staticmethod
    def list_variants(db: Session, product_id: UUID) -> List[ProductVariant]:
        """List all variants for a product."""
        return db.query(ProductVariant).filter(ProductVariant.product_id == product_id).all()

    @staticmethod
    def update_variant(db: Session, variant_id: UUID, variant_data: VariantUpdate) -> Optional[ProductVariant]:
        """Update an existing variant."""
        variant = db.query(ProductVariant).filter(ProductVariant.id == variant_id).first()
        if not variant:
            return None

        update_data = variant_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(variant, field, value)

        db.commit()
        db.refresh(variant)
        logger.info(f"Updated variant: {variant.id} - {variant.sku}")
        return variant

    @staticmethod
    def delete_variant(db: Session, variant_id: UUID) -> bool:
        """
        Delete a variant permanently.
        Returns True if successful, False if variant not found.
        """
        variant = db.query(ProductVariant).filter(ProductVariant.id == variant_id).first()
        if not variant:
            return False

        db.delete(variant)
        db.commit()
        logger.info(f"Deleted variant: {variant_id}")
        return True
