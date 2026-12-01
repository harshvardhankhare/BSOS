from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import Principal, current_principal
from app.models import Product, StockMovement
from app.schemas import ProductCreate, ProductOut, ProductUpdate, StockAdjustment, StockMovementOut

router = APIRouter(prefix="/products", tags=["inventory"])


@router.get("", response_model=list[ProductOut])
def list_products(
    q: str | None = None,
    low_stock: bool = False,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> list[Product]:
    query = select(Product).where(Product.business_id == principal.business_id, Product.is_active.is_(True))
    if q:
        query = query.where(Product.name.ilike(f"%{q}%") | Product.sku.ilike(f"%{q}%"))
    if low_stock:
        query = query.where(Product.quantity_on_hand <= Product.reorder_level)
    return list(db.scalars(query.order_by(Product.name).limit(limit).offset(offset)))


@router.get("/{product_id}", response_model=ProductOut)
def get_product(
    product_id: str,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> Product:
    product = db.scalar(select(Product).where(
        Product.id == product_id, Product.business_id == principal.business_id
    ))
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.get("/{product_id}/stock-movements", response_model=list[StockMovementOut])
def list_stock_movements(
    product_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> list[StockMovement]:
    product = db.scalar(select(Product.id).where(
        Product.id == product_id, Product.business_id == principal.business_id
    ))
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return list(db.scalars(
        select(StockMovement).where(
            StockMovement.product_id == product_id,
            StockMovement.business_id == principal.business_id,
        ).order_by(StockMovement.created_at.desc()).limit(limit).offset(offset)
    ))


@router.post("", response_model=ProductOut, status_code=201)
def create_product(
    payload: ProductCreate,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> Product:
    product = Product(business_id=principal.business_id, **payload.model_dump())
    db.add(product)
    db.flush()
    if product.quantity_on_hand:
        db.add(StockMovement(
            business_id=principal.business_id, product_id=product.id,
            quantity_delta=product.quantity_on_hand, reason="opening_balance", created_by=principal.user_id,
        ))
    db.commit()
    db.refresh(product)
    return product


@router.patch("/{product_id}", response_model=ProductOut)
def update_product(
    product_id: str,
    payload: ProductUpdate,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> Product:
    product = db.scalar(select(Product).where(Product.id == product_id, Product.business_id == principal.business_id))
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    for key, value in payload.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(product, key, value)
    db.commit()
    db.refresh(product)
    return product


@router.post("/{product_id}/stock-adjustments", response_model=ProductOut)
def adjust_stock(
    product_id: str,
    payload: StockAdjustment,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> Product:
    product = db.scalar(select(Product).where(
        Product.id == product_id, Product.business_id == principal.business_id
    ).with_for_update())
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    new_quantity = product.quantity_on_hand + payload.quantity_delta
    if new_quantity < 0:
        raise HTTPException(status_code=409, detail="Stock cannot become negative")
    product.quantity_on_hand = new_quantity
    db.add(StockMovement(
        business_id=principal.business_id, product_id=product.id,
        quantity_delta=payload.quantity_delta, reason=payload.reason,
        note=payload.note, created_by=principal.user_id,
    ))
    db.commit()
    db.refresh(product)
    return product

