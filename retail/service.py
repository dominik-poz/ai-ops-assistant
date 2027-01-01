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

    return [
        {
            "id": product["ProductID"],
            "name": product["ProductName"],
            "category_id": product["CategoryID"],
            "price": product["UnitPrice"],
            "stock": product["UnitsInStock"],
        }
        for product in products
    ]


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