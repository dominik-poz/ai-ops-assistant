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
from urllib.parse import urljoin, urlparse

NORTHWIND_URL = (
    "https://services.odata.org/V4/Northwind/Northwind.svc"
)

TIMEOUT = 10

# Functions for retrieving Northwind OData entities
def fetch_odata(entity, params=None):
    """
    Retrieve all pages from a public Northwind OData entity.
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

    results = []
    current_params = params

    # Loop through paginated results until no more pages are available
    while url:
        response = requests.get(
            url,
            params=current_params,
            headers={"Accept": "application/json"},
            timeout=TIMEOUT,
            allow_redirects=False,
        )

        response.raise_for_status()

        data = response.json()

        results.extend(data.get("value", []))

        next_link = data.get("@odata.nextLink")

        # Validate the nextLink URL to ensure it is within the Northwind service
        if next_link:

            # Construct the full URL for the next page
            next_url = urljoin(
                NORTHWIND_URL + "/",
                next_link
            )

            # Verify that the next URL is within the Northwind service domain
            parsed = urlparse(next_url)
            base = urlparse(NORTHWIND_URL)

            # Check that the next URL is valid and within the Northwind service
            if (
                parsed.scheme != "https"
                or parsed.netloc != base.netloc
                or not parsed.path.startswith(base.path + "/")
            ):
                raise ValueError("Invalid OData pagination URL")

            url = next_url
        else:
            url = None

        current_params = None

    return results