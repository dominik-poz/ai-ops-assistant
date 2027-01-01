# ==========================================================
# ERP Retail Analytics
# File: northwind_client.py
#
# Description:
# Client for retrieving public demonstration retail data
# from the Northwind OData V4 service.
#
# Data source:
# https://services.odata.org/V4/Northwind/Northwind.svc/
#
# This module does not connect to any private ERP system.
# ==========================================================

import requests

NORTHWIND_URL = (
    "https://services.odata.org/V4/Northwind/Northwind.svc"
)

TIMEOUT = 10


def fetch_odata(entity, params=None):
    """
    Retrieve data from a public Northwind OData entity.
    """

    allowed_entities = {
        "Products",
        "Categories",
        "Orders",
        "Order_Details",
        "Customers",
    }

    if entity not in allowed_entities:
        raise ValueError("Unsupported Northwind entity")

    url = f"{NORTHWIND_URL}/{entity}"

    response = requests.get(
        url,
        params=params,
        headers={"Accept": "application/json"},
        timeout=TIMEOUT,
        allow_redirects=False,
    )

    response.raise_for_status()

    data = response.json()

    return data.get("value", [])