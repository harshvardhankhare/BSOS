from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import Principal, current_principal
from app.models import Business, Invoice, InvoiceLine
from app.schemas import DashboardItem, SalesDashboard

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

PERIOD_DAYS = {"7d": 7, "15d": 15, "1m": 30}


@router.get("/sales", response_model=SalesDashboard)
def sales_dashboard(
    period: str = Query(default="today", pattern="^(today|7d|15d|1m)$"),
    principal: Principal = Depends(current_principal),
    db: Session = Depends(get_db),
) -> SalesDashboard:
    business = db.get(Business, principal.business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")
    try:
        timezone = ZoneInfo(business.timezone)
    except ZoneInfoNotFoundError:
        raise HTTPException(status_code=500, detail="Business timezone is invalid") from None

    today = datetime.now(timezone).date()
    days = 1 if period == "today" else PERIOD_DAYS[period]
    start_date = today - timedelta(days=days - 1)
    start_at = datetime.combine(start_date, time.min, tzinfo=timezone).astimezone(UTC)
    end_at = datetime.combine(today + timedelta(days=1), time.min, tzinfo=timezone).astimezone(UTC)

    known_profit = InvoiceLine.line_total - func.round(InvoiceLine.cost_price * InvoiceLine.quantity)
    profit_sum = func.sum(case((InvoiceLine.cost_price.is_not(None), known_profit), else_=0))
    missing_cost_count = func.sum(case((InvoiceLine.cost_price.is_(None), 1), else_=0))
    rows = db.execute(
        select(
            InvoiceLine.product_id,
            InvoiceLine.description,
            InvoiceLine.unit,
            func.sum(InvoiceLine.quantity).label("quantity_sold"),
            func.sum(InvoiceLine.line_total).label("sales_total"),
            profit_sum.label("known_profit"),
            missing_cost_count.label("missing_cost_count"),
        )
        .join(Invoice, Invoice.id == InvoiceLine.invoice_id)
        .where(
            Invoice.business_id == principal.business_id,
            Invoice.status == "issued",
            Invoice.issued_at >= start_at,
            Invoice.issued_at < end_at,
        )
        .group_by(InvoiceLine.product_id, InvoiceLine.description, InvoiceLine.unit)
        .order_by(func.sum(InvoiceLine.quantity).desc(), func.sum(InvoiceLine.line_total).desc())
    ).all()

    items = [
        DashboardItem(
            product_id=row.product_id,
            name=row.description,
            unit=row.unit,
            quantity_sold=row.quantity_sold,
            sales_total=int(row.sales_total),
            profit=None if row.missing_cost_count else int(row.known_profit),
            profit_complete=row.missing_cost_count == 0,
        )
        for row in rows
    ]
    total_sales = sum(item.sales_total for item in items)
    complete = all(item.profit_complete for item in items)
    profit = sum(item.profit or 0 for item in items) if complete else None
    return SalesDashboard(
        period=period,
        start_date=start_date,
        end_date=today,
        timezone=business.timezone,
        currency=business.currency,
        products_sold=len(items),
        sales_total=total_sales,
        profit=profit,
        profit_complete=complete,
        items=items,
        most_sold_items=items[:5],
    )
