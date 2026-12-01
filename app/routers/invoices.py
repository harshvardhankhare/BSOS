from decimal import Decimal, ROUND_HALF_UP

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.dependencies import Principal, current_principal
from app.models import Business, Invoice, InvoiceLine, Product, StockMovement
from app.schemas import InvoiceCreate, InvoiceOut

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.get("", response_model=list[InvoiceOut])
def list_invoices(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> list[Invoice]:
    query = select(Invoice).options(selectinload(Invoice.lines)).where(
        Invoice.business_id == principal.business_id
    ).order_by(Invoice.issued_at.desc()).limit(limit).offset(offset)
    return list(db.scalars(query))


@router.post("", response_model=InvoiceOut, status_code=201)
def create_invoice(
    payload: InvoiceCreate,
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> Invoice:
    requested: dict[str, Decimal] = {}
    for line in payload.lines:
        requested[line.product_id] = requested.get(line.product_id, 0) + line.quantity
    products = list(db.scalars(
        select(Product).where(
            Product.business_id == principal.business_id,
            Product.id.in_(requested),
            Product.is_active.is_(True),
        ).order_by(Product.id).with_for_update()
    ))
    by_id = {product.id: product for product in products}
    if len(by_id) != len(requested):
        raise HTTPException(status_code=404, detail="One or more products were not found")
    for product_id, quantity in requested.items():
        if by_id[product_id].quantity_on_hand < quantity:
            raise HTTPException(status_code=409, detail=f"Insufficient stock for SKU {by_id[product_id].sku}")

    line_rows = []
    subtotal = 0
    for item in payload.lines:
        product = by_id[item.product_id]
        price = product.selling_price if item.unit_price is None else item.unit_price
        total = int((Decimal(price) * item.quantity).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        subtotal += total
        line_rows.append(InvoiceLine(
            product_id=product.id, description=product.name, unit=product.unit,
            quantity=item.quantity, unit_price=price, cost_price=product.cost_price, line_total=total,
        ))
    # Serialize invoice number allocation per business to avoid duplicate numbers under concurrency.
    db.scalar(select(Business).where(Business.id == principal.business_id).with_for_update())
    count = db.scalar(select(func.count(Invoice.id)).where(Invoice.business_id == principal.business_id)) or 0
    invoice = Invoice(
        business_id=principal.business_id, number=f"INV-{count + 1:06d}",
        customer_name=payload.customer_name.strip(), customer_email=str(payload.customer_email).lower() if payload.customer_email else None,
        subtotal=subtotal, tax_total=payload.tax_total, total=subtotal + payload.tax_total,
        created_by=principal.user_id, lines=line_rows,
    )
    db.add(invoice)
    db.flush()
    for product_id, quantity in requested.items():
        product = by_id[product_id]
        product.quantity_on_hand -= quantity
        db.add(StockMovement(
            business_id=principal.business_id, product_id=product.id, quantity_delta=-quantity,
            reason="sale", reference=invoice.number, created_by=principal.user_id,
        ))
    db.commit()
    return db.scalar(
        select(Invoice).options(selectinload(Invoice.lines)).where(Invoice.id == invoice.id)
    )

