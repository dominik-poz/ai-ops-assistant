# ==========================================================
# ERP Retail Analytics
# File: routes.py
#
# Description:
# REST API endpoints for public Northwind demonstration data.
# ==========================================================

from fastapi import APIRouter, HTTPException, Query
from requests.exceptions import RequestException

# Import business service functions for retail data
from retail.service import (
    get_products,
    get_product_summary,
    get_sales_summary,
)

router = APIRouter(
    prefix="/retail",
    tags=["ERP Retail Analytics"],
)


# =========================
# API Endpoints
# =========================

# Product data endpoint
@router.get("/products")
def products(limit: int = Query(default=20, ge=1, le=100)):
    try:
        return get_products(limit)
    except (RequestException, ValueError):
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve retail product data",
        )

# Product summary endpoint
@router.get("/summary")
def summary():
    try:
        return get_product_summary()
    except (RequestException, ValueError):
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve retail summary",
        )

# Sales summary endpoint
@router.get("/sales/summary")
def sales_summary():
    try:
        return get_sales_summary()
    except (RequestException, ValueError):
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve retail sales summary",
        )