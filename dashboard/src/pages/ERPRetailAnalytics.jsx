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
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
    const fetchProducts = async () => {
        try {
        const response = await axios.get("/api/retail/products?limit=20");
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
          Sales Overview
        </h2>

        <p>
          Sales performance metrics and revenue trends
          will be displayed here.
        </p>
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
                    <th>Product Name</th>
                    <th>Category</th>
                    <th>Unit Price</th>
                    <th>Stock</th>
                </tr>
                </thead>

                <tbody>
                {products.map((product) => (
                    <tr key={product.id}>
                    <td>{product.id}</td>
                    <td>{product.name}</td>
                    <td>{product.category_id}</td>
                    <td>${product.price?.toFixed(2)}</td>
                    <td>{product.stock}</td>
                    </tr>
                ))}
                </tbody>
            </table>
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