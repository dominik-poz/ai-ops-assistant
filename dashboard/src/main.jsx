import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";

import "./index.css";
import App from "./App.jsx";
import ERPRetailAnalytics from "./pages/ERPRetailAnalytics.jsx";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<App />} />
        <Route
          path="/erp-retail-analytics"
          element={<ERPRetailAnalytics />}
        />
      </Routes>
    </BrowserRouter>
  </StrictMode>
);