# ==========================================================
# ERP Retail Analytics
# File: service.py
#
# Description:
# Business service for transforming public Northwind
# demonstration data into retail analytics models.
#
# No proprietary or employer-related data is used.
# ==========================================================

from retail.northwind_client import fetch_odata
from time import monotonic
from threading import Lock

# Cache configuration for sales summary data
SALES_CACHE_TTL = 900  # 15 minutes

_sales_cache = None
_sales_cache_expires = 0.0
_sales_cache_lock = Lock()

# Functions for retail product data
def get_products(limit=20):
    """
    Retrieve and normalize product data.
    """

    products = fetch_odata(
        "Products",
        {
            "$top": limit,
            "$select": (
                "ProductID,ProductName,"
                "CategoryID,UnitPrice,UnitsInStock"
            ),
        },
    )

    categories = fetch_odata(
        "Categories",
        {
            "$select": "CategoryID,CategoryName"
        },
    )

    category_map = {
        category["CategoryID"]: category["CategoryName"]
        for category in categories
    }

    return [
        {
            "id": product["ProductID"],
            "name": product["ProductName"],
            "category_id": product["CategoryID"],
            "category_name": category_map.get(
                product["CategoryID"],
                "Unknown"
            ),
            "price": product["UnitPrice"],
            "stock": product["UnitsInStock"],
        }
        for product in products
    ]

# Functions for retail analytics
def get_product_summary():
    """
    Return basic product inventory statistics.
    """

    products = get_products(limit=50)

    total_products = len(products)

    total_stock = sum(
        product["stock"] or 0
        for product in products
    )

    average_price = (
        sum(product["price"] or 0 for product in products)
        / total_products
        if total_products
        else 0
    )

    return {
        "total_products": total_products,
        "total_stock": total_stock,
        "average_price": round(average_price, 2),
    }

# Functions for retail sales data with caching
def get_sales_summary():
    """
    Return sales statistics with a 15-minute in-memory cache.
    """

    global _sales_cache, _sales_cache_expires

    now = monotonic()

    if _sales_cache is not None and now < _sales_cache_expires:
        return _sales_cache.copy()

    with _sales_cache_lock:
        now = monotonic()

        if _sales_cache is not None and now < _sales_cache_expires:
            return _sales_cache.copy()

        orders = fetch_odata(
            "Orders",
            {"$select": "OrderID"},
        )

        order_details = fetch_odata(
            "Order_Details",
            {
                "$select": (
                    "OrderID,UnitPrice,Quantity,Discount"
                )
            },
        )

        total_orders = len(orders)

        total_revenue = sum(
            detail["UnitPrice"]
            * detail["Quantity"]
            * (1 - detail["Discount"])
            for detail in order_details
        )

        result = {
            "total_orders": total_orders,
            "total_revenue": round(total_revenue, 2),
        }

        _sales_cache = result
        _sales_cache_expires = monotonic() + SALES_CACHE_TTL

        return result.copy()