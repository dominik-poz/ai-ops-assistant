// ==========================================================
// Industrial AI Ops Assistant - ERP Retail Analytics
// File: ERPRetailAnalytics.jsx
//
// Description:
// React dashboard for retail product analytics using
// public Northwind OData demonstration data.
//
// Features:
// - Product inventory overview
// - Retail KPI visualization
// - Product data exploration
//
// Author: Dominik Dembicki
// Version: 1.0.0
// ==========================================================

import { useEffect, useState } from "react";
import axios from "axios";

import "../App.css";
import Navigation from "../components/Navigation";


export default function ERPRetailAnalytics() {

    const [products, setProducts] = useState([]);
    const [searchTerm, setSearchTerm] = useState(""); // State for search input
    const [selectedCategory, setSelectedCategory] = useState("all"); // State for category filter
    const [priceSort, setPriceSort] = useState("none"); // State for price sorting
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [salesSummary, setSalesSummary] = useState(null);
    const [salesLoading, setSalesLoading] = useState(true);
    const [salesError, setSalesError] = useState(null);

    // Fetch retail products from the backend API on component mount
    useEffect(() => {
    const fetchProducts = async () => {
        try {
        const response = await axios.get("/api/retail/products?limit=50");
        setProducts(response.data);
        } catch (err) {
        console.error("Failed to fetch retail products:", err);
        setError("Unable to load product data.");
        } finally {
        setLoading(false);
        }
    };

    fetchProducts();
    }, []);

    // Fetch sales summary data from the backend API on component mount
    useEffect(() => {
    const fetchSalesSummary = async () => {
        try {
            const response = await axios.get(
                "/api/retail/sales/summary"
            );

            setSalesSummary(response.data);
        } catch (err) {
            console.error("Failed to fetch sales summary:", err);
            setSalesError("Unable to load sales data.");
        } finally {
            setSalesLoading(false);
        }
    };

    fetchSalesSummary();
}, []);

  // Filter and sort products based on search term, category, and price
    const categories = [
        ...new Map(
            products
                .filter((product) => product.category_id != null)
                .map((product) => [
                    product.category_id,
                    {
                        id: product.category_id,
                        name: product.category_name || "Unknown",
                    },
                ])
        ).values()
    ].sort((a, b) => a.name.localeCompare(b.name));

    const filteredProducts = products
        .filter((product) => {
            const matchesName = product.name
                .toLowerCase()
                .includes(searchTerm.trim().toLowerCase());

            const matchesCategory =
                selectedCategory === "all" ||
                String(product.category_id) === selectedCategory;

            return matchesName && matchesCategory;
        })
        .sort((a, b) => {
            if (priceSort === "asc") {
                return (a.price ?? 0) - (b.price ?? 0);
            }

            if (priceSort === "desc") {
                return (b.price ?? 0) - (a.price ?? 0);
            }

            return 0;
        });

    // Render the dashboard UI    
    return (
    <div
      style={{
        fontFamily: "Arial",
        padding: "12px",
        maxWidth: "1400px",
        margin: "0 auto",
      }}
    >
      <header className="dashboard-brand">
        <div className="dashboard-brand__copy">
          <h1 className="dashboard-brand__title">
            ERP Retail <span>Analytics</span>
          </h1>
          <p className="dashboard-brand__byline">
            -- by Dom --
          </p>
        </div>
      </header>

      <Navigation />

      <section
        className="dashboard-panel"
        aria-labelledby="erp-overview-heading"
      >
        <h2
          className="dashboard-panel__heading"
          id="erp-overview-heading"
        >
          Project Overview
        </h2>

        <div className="overview-grid">
          <p>
            <strong>ERP Retail Analytics</strong> is a personal
            portfolio project demonstrating enterprise system
            integration, retail data processing, and business
            analytics using REST APIs and OData.
          </p>

          <div className="overview-highlights">
            <div>📊 Sales Analytics</div>
            <div>🛍️ Product Insights</div>
            <div>🔗 ERP API Integration</div>
            <div>📈 Business Intelligence</div>
          </div>
        </div>
                <div className="overview-grid">
          <p>
        <strong>Disclaimer:</strong> This is an independent, personal portfolio
        project developed for educational and demonstration purposes. It is not
        affiliated with any employer and does not incorporate proprietary systems,
        confidential information, or internal business processes.
      </p>
        </div>
      </section>

      <section
        className="dashboard-panel"
        aria-labelledby="sales-heading"
      >
        <h2
          className="dashboard-panel__heading"
          id="sales-heading"
        >
          Sales Overview (Last 15 Minutes Cache)
        </h2>

      {salesLoading && <p>Loading sales data...</p>}

      {salesError && <p role="alert">{salesError}</p>}

      {!salesLoading && !salesError && salesSummary && (
          <div className="overview-highlights">
              <div>
                  📦 Total Orders:{" "}
                  <strong>{salesSummary.total_orders}</strong>
              </div>

              <div>
                  💰 Total Revenue:{" "}
                  <strong>
                      {salesSummary.total_revenue.toLocaleString(
                          "en-US",
                          {
                              minimumFractionDigits: 2,
                              maximumFractionDigits: 2,
                          }
                      )}
                  </strong>
              </div>
          </div>
      )}
      </section>

        <section
        className="dashboard-panel"
        aria-labelledby="products-heading"
        >
        <h2
            className="dashboard-panel__heading"
            id="products-heading"
        >
            Product Analytics
        </h2>

        {loading && <p>Loading products...</p>}

        {error && <p role="alert">{error}</p>}

        {!loading && !error && (
            <div className="retail-table-wrapper">
            <table className="retail-table">
                <thead>
                <tr>
                    <th>Product ID</th>
                    <th>
                      <div className="retail-column-filter">
                          <span>Product Name</span>

                          <input
                              type="search"
                              placeholder="Search..."
                              aria-label="Filter products by name"
                              value={searchTerm}
                              onChange={(e) => setSearchTerm(e.target.value)}
                          />
                      </div>
                  </th>
                  <th>
                        <div className="retail-column-filter">
                            <span>Category</span>

                            <select
                                aria-label="Filter products by category"
                                value={selectedCategory}
                                onChange={(e) => setSelectedCategory(e.target.value)}
                            >
                                <option value="all">All categories</option>

                                      {categories.map((category) => (
                                <option key={category.id} value={String(category.id)}>
                                    {category.name}
                                </option>
                            ))}
                            </select>
                        </div>
                    </th>
                    <th>
                        <div className="retail-column-filter">
                            <span>Unit Price</span>

                            <select
                                aria-label="Sort products by price"
                                value={priceSort}
                                onChange={(e) => setPriceSort(e.target.value)}
                            >
                                <option value="none">Default order</option>
                                <option value="asc">Price: Low to High</option>
                                <option value="desc">Price: High to Low</option>
                            </select>
                        </div>
                    </th>
                    <th>Stock</th>
                </tr>
                </thead>

                <tbody>
                {filteredProducts.map((product) => (
                    <tr key={product.id}>
                    <td>{product.id}</td>
                    <td>{product.name}</td>
                    <td>{product.category_name || "Unknown"}</td>
                    <td>${product.price?.toFixed(2)}</td>
                    <td>{product.stock}</td>
                    </tr>
                ))}
                </tbody>
            </table>
            {filteredProducts.length === 0 && (
            <p>No products found.</p>
        )}
            </div>
        )}
        </section>

      <section
        className="dashboard-panel"
        aria-labelledby="integration-heading"
      >
        <h2
          className="dashboard-panel__heading"
          id="integration-heading"
        >
          ERP Integration Status
        </h2>

        <p>
          REST API and OData integration status
          will be displayed here.
        </p>
      </section>
    </div>
  );
}