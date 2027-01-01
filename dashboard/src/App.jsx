// ==========================================================
// Industrial AI Ops Assistant
// File: App.jsx
//
// Description:
// Main React dashboard for infrastructure monitoring,
// anomaly visualization, AI-powered operational insights,
// and Root Cause Analysis (RAG).
//
// Features:
// - Real-time infrastructure monitoring
// - Anomaly detection visualization
// - AI Assistant (Ollama / Llama 3.2)
// - Root Cause Analysis (RAG)
// - Interactive historical metrics dashboards
//
// Version: 1.0.0
// ==========================================================

import { useEffect, useState } from "react";
import axios from "axios";
import "./App.css";

import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from "chart.js";

import { Line } from "react-chartjs-2";

// Custom components for AI Ops workflow and AI question answering
import LiveIncidentFlow from "./components/AIOpsWorkflow";
import AskAI from "./components/AskAI";

// Navigation component for routing between dashboard sections
import Navigation from "./components/Navigation";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
);


function formatMetric(value, digits = 0) {
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(digits) : "0";
}

function formatSopName(value) {
  const name = String(value).split(/[\\/]/).pop() || "";
  return name.replace(/\.txt$/i, "");
}

export default function App() {
  // API base URL and polling settings.
  const API = "/api";
  const TIME_RANGE_OPTIONS = [1, 6, 24, 72, 168];

  const [timeRange, setTimeRange] = useState(24);

  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [anomalies, setAnomalies] = useState(null);
  const [overview, setOverview] = useState(null);
  const [history, setHistory] = useState([]);
  const [latestAnomalies, setLatestAnomalies] = useState([]);


  // RAG
  const [rcaResult, setRcaResult] = useState(null);
  const [loadingRca, setLoadingRca] = useState(false);
  const [rcaSnapshot, setRcaSnapshot] = useState(null);

  // Determine the severity level of a metric based on its value.
  function getCpuSeverity(cpu) {
    if (cpu < 50) return "LOW_CPU";
    if (cpu < 80) return "MEDIUM_CPU";
    return "HIGH_CPU";
  }

  function getMemorySeverity(memory) {
    if (memory < 60) return "LOW_MEMORY";
    if (memory < 85) return "MEDIUM_MEMORY";
    return "HIGH_MEMORY";
  }

  function getDiskSeverity(disk) {
    if (disk < 70) return "LOW_DISK";
    if (disk < 90) return "MEDIUM_DISK";
    return "HIGH_DISK";
  }

  function getLoadSeverity(load) {
    if (load < 2) return "LOW_LOAD";
    if (load < 5) return "MEDIUM_LOAD";
    return "HIGH_LOAD";
  }

  // Fetch the root cause analysis for the latest anomaly.
  async function analyzeRca() {
    try {
      setLoadingRca(true);
      const snapshot = {
        cpu: formatMetric(metrics?.cpu),
        memory: formatMetric(metrics?.memory),
        disk: formatMetric(metrics?.disk),
        load: formatMetric(metrics?.load, 2),
      };
      setRcaSnapshot(snapshot);

      const response = await axios.post(
        `${API}/root-cause`,
        {
          description: `
          CPU Usage: ${snapshot.cpu}% (${getCpuSeverity(snapshot.cpu)})

          Memory Usage: ${snapshot.memory}% (${getMemorySeverity(snapshot.memory)})

          Disk Usage: ${snapshot.disk}% (${getDiskSeverity(snapshot.disk)})

          Load Average: ${snapshot.load} (${getLoadSeverity(snapshot.load)})
          `,
        },
      );
      setRcaResult(response.data);
    } catch (err) {
      console.error(err);
        setRcaResult({
          analysis:
          "Unable to generate root cause analysis.",
          matched_incidents: [],
        });
    } finally {
      setLoadingRca(false);
    }
  }

  // Load both live and historical data from the API.
  async function loadLiveData() {
    try {
      const [healthRes, metricsRes, anomaliesCountRes] = await Promise.all([
        axios.get(`${API}/health`),
        axios.get(`${API}/metrics/latest`),
        axios.get(`${API}/anomalies/count`),
      ]);

      setHealth(healthRes.data);
      setMetrics(metricsRes.data);
      setAnomalies(anomaliesCountRes.data);
    } catch (err) {
        console.error(err);
        setHealth(null);
        setMetrics(null);
        setAnomalies(null);
    }
  }

  async function loadHistoricalData() {
    try {
      const [historyRes, latestAnomaliesRes, overviewRes] = await Promise.all([
        axios.get(`${API}/metrics/history_by_hours?hours=${timeRange}`),
        axios.get(`${API}/anomalies?limit=100`),
        axios.get(`${API}/overview?hours=${timeRange}`),
      ]);

      setHistory(historyRes.data);
      setLatestAnomalies(latestAnomaliesRes.data);
      setOverview(overviewRes.data);
    } catch (err) {
        console.error(err);
        setHistory([]);
        setLatestAnomalies([]);
        setOverview(null);
    }
  }

  // Initial data load and periodic refresh of live data.
  useEffect(() => {
    loadLiveData();

    const timer = setInterval(() => {
      loadLiveData();
    }, 5000);

    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
  loadHistoricalData();
}, [timeRange]);


  const formatTimestamp = (timestamp, includeTime = false) => {
    const match = timestamp?.match(
      /^\d{4}-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/,
    );
    if (!match) return timestamp || "";

    const [, month, day, hours, minutes] = match;
    const monthName = new Date(Date.UTC(2000, Number(month) - 1, 1))
      .toLocaleString("en-US", { month: "short", timeZone: "UTC" })
      .toUpperCase();
    const dateLabel = `${day}-${monthName}`;
    return includeTime ? `${dateLabel} ${hours}:${minutes}` : dateLabel;
  };

  // Build the chart label list and anomaly marker lookup.
  const anomalyTimes = latestAnomalies.map((item) => item.timestamp);
  const labels = history.map((item) =>
    formatTimestamp(item.timestamp, timeRange <= 24),
  );

  const createLineSeries = (
    label,
    key,
    color,
    extraOptions = {},
  ) => ({
    label,
    data: history.map((item) => item[key]),
    borderColor: color,
    backgroundColor: color,
    fill: false,
    borderWidth: 2,
    borderCapStyle: "round",
    pointRadius: 0,
    pointHoverRadius: 4,
    pointHoverBackgroundColor: "#fff",
    pointHoverBorderWidth: 2,
    tension: 0.24,
    ...extraOptions,
  });

// =========================
// CHARTS 
// =========================

  const cpuChart = {
    labels,
    datasets: [
      createLineSeries("CPU %", "cpu", "#2563eb"),
      {
        label: "Anomalies",
        data: history.map((item) =>
          anomalyTimes.includes(item.timestamp) ? item.cpu : null,
        ),
        borderColor: "#dc2626",
        backgroundColor: "#dc2626",
        pointRadius: 5,
        pointHoverRadius: 7,
        pointBackgroundColor: "#fff",
        pointBorderColor: "#dc2626",
        pointBorderWidth: 2,
        showLine: false,
      },
    ],
  };

  const ramChart = {
    labels,
    datasets: [
      createLineSeries("RAM %", "memory", "#0f9f6e"),
    ],
  };

  const loadChart = {
    labels,
    datasets: [
      createLineSeries("LOAD", "load", "#7c3aed"),
    ],
  };

  const networkChart = {
  labels,
  datasets: [
    createLineSeries(
      "TX MB/min",
      "tx_mb_per_min",
      "#2563eb"
    ),
    createLineSeries(
      "RX MB/min",
      "rx_mb_per_min",
      "#10b981"
    ),
  ],
};

  const chartLabelColor = window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "#cbd5e1"
    : "#475569";
  const chartGridColor = window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "rgba(203, 213, 225, 0.18)"
    : "rgba(71, 85, 105, 0.2)";

  const createChartOptions = (yAxisTitle, showLegend = false) => ({
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      mode: "index",
      intersect: false,
    },
    plugins: {
      legend: {
        display: showLegend,
        position: "top",
        align: "end",
        labels: {
          color: chartLabelColor,
          usePointStyle: true,
          pointStyle: "circle",
          boxWidth: 8,
          boxHeight: 8,
          padding: 16,
          font: { size: 12, weight: 600 },
        },
      },
      tooltip: {
        backgroundColor: "#111827",
        titleColor: "#fff",
        bodyColor: "#f1f5f9",
        borderColor: "rgba(148, 163, 184, 0.3)",
        borderWidth: 1,
        cornerRadius: 6,
        padding: 10,
        displayColors: true,
        usePointStyle: true,
        titleFont: { size: 13, weight: 600 },
        bodyFont: { size: 13 },
        callbacks: {
          title: (items) => {
            const timestamp = history[items[0]?.dataIndex]?.timestamp;
            return timestamp ? formatTimestamp(timestamp, true) : "";
          },
        },
      },
    },
    scales: {
      x: {
        title: {
          display: true,
          text: "Time",
          color: chartLabelColor,
          font: { size: 13, weight: 600 },
          padding: { top: 8 },
        },
        grid: { display: false },
        border: { display: false },
        ticks: {
          color: chartLabelColor,
          maxTicksLimit:
            timeRange === 72 ? 3 : timeRange >= 168 ? 7 : timeRange <= 24 ? 6 : 8,
          minRotation: 45,
          maxRotation: 45,
          font: { size: 12, weight: 600 },
        },
      },
      y: {
        title: {
          display: true,
          text: yAxisTitle,
          color: chartLabelColor,
          font: { size: 13, weight: 600 },
          padding: { bottom: 8 },
        },
        beginAtZero: true,
        grid: {
          color: chartGridColor,
          drawTicks: false,
        },
        border: { display: false },
        ticks: {
          color: chartLabelColor,
          padding: 8,
          font: { size: 12, weight: 600 },
        },
      },
    },
  });

  const cpuChartOptions = createChartOptions("CPU (%)", true);
  const ramChartOptions = createChartOptions("Memory (%)");
  const loadChartOptions = createChartOptions("Load");
  const networkChartOptions = createChartOptions("Traffic MB/min", true);

  const periodAnomalies = overview?.anomalies_in_period || 0;

  return (

// =========================
// HTML Structure and Layout 
// =========================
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
            Industrial AI Ops <span>Assistant</span>
          </h1>
          <p className="dashboard-brand__byline">
           -- by Dom --
          </p>
        </div>
      </header>

      <Navigation />

      <section className="dashboard-panel" aria-labelledby="project-heading">
        <h2 className="dashboard-panel__heading" id="project-heading">
          Project Overview
        </h2>
        <div className="overview-grid">
          <p>
            <strong>Industrial AI Ops Assistant</strong> is a personal AIOps platform
            built as part of my software engineering portfolio to explore how AI
            can support modern infrastructure monitoring and IT operations. The goal is to transform raw
            infrastructure telemetry into actionable insights, helping engineers
            detect anomalies, investigate incidents, and understand system
            behavior faster or even resolve issues automatically.
          </p>
            <div className="overview-highlights">
              <div>📊 Metrics collected every minute</div>
              <div>🚨 ML-powered anomaly detection</div>
              <div>🧠 RAG-based Root Cause Analysis</div>
              <div>🤖 Natural language AI assistant</div>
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
        className="health-card"
        data-status={health?.status?.toLowerCase() || "loading"}
        aria-label="Virtual Machine Health"
      >
        <div className="health-card__identity">
          <span className="health-card__icon" aria-hidden="true">
            +
          </span>
          <div>
            <h2>Virtual Machine Health</h2>
            <p>Live system status</p>
          </div>
        </div>
        <span className="health-status">
          <span className="health-status__dot" />
          {(health?.status || "loading").toUpperCase()}
        </span>
      </section>

      <section className="metrics-grid" aria-label="System metrics">
        <article className="metric-card metric-card--cpu">
          <div className="metric-card__label">CPU</div>
          <div className="metric-card__value">
            {metrics?.cpu || 0}
            <span>%</span>
          </div>
          <div className="metric-card__caption">Processor usage</div>
        </article>
        <article className="metric-card metric-card--ram">
          <div className="metric-card__label">RAM</div>
          <div className="metric-card__value">
            {metrics?.memory || 0}
            <span>%</span>
          </div>
          <div className="metric-card__caption">Memory usage</div>
        </article>
        <article className="metric-card metric-card--load">
          <div className="metric-card__label">LOAD</div>
          <div className="metric-card__value">
            {metrics?.load != null
            ? metrics.load.toFixed(2)
            : "0.00"}
          </div>
          <div className="metric-card__caption">System load</div>
        </article>
        <article className="metric-card metric-card--disk">
          <div className="metric-card__label">DISK</div>
          <div className="metric-card__value">
            {metrics?.disk || 0}
            <span>%</span>
          </div>
          <div className="metric-card__caption">Storage usage</div>
        </article>
        <article className="metric-card metric-card--alerts">
          <div className="metric-card__label">ALERTS IN SELECTED PERIOD</div>
          <div className="metric-card__value">{periodAnomalies}</div>
          <div className="metric-card__caption">Detected anomalies</div>
        </article>
        <article className="metric-card metric-card--RX">
        <div className="metric-card__label">
          NETWORK RX
        </div>

        <div className="metric-card__value">
          {metrics?.rx_mb_per_min?.toFixed(2) || "0.00"}
          <span>MB/m</span>
        </div>

        <div className="metric-card__caption">
          Incoming traffic
        </div>
      </article>
              <article className="metric-card metric-card--TX">
        <div className="metric-card__label">
          NETWORK TX
        </div>

        <div className="metric-card__value">
          {metrics?.tx_mb_per_min?.toFixed(2) || "0.00"}
          <span>MB/m</span>
        </div>

        <div className="metric-card__caption">
          Outgoing traffic
        </div>
      </article>
      </section>

      <section
        className="dashboard-panel"
        aria-labelledby="incident-flow-heading"
      >
        <h2
          className="dashboard-panel__heading"
          id="incident-flow-heading"
        >
          🚀 My AI Ops Workflow
        </h2>

        <LiveIncidentFlow />
      </section>
       <section
        className="dashboard-panel ai-panel tiy-panel"
        aria-labelledby="tiy-heading"
      >
            <div className="overview-tips">
            <h3>🚀 Try it yourself</h3>
            <p>Explore historical metrics, review detected anomalies, run Root Cause Analysis, and ask the AI assistant questions such as:</p>
            <ul>
              <li>How many anomalies were detected during the last 24 hours?</li>
              <li>What was the average CPU usage?</li>
              <li>Summarize system health for the selected period.</li>
            </ul>
          </div>
      </section>

      <section
        className="dashboard-panel ai-panel rag-panel"
        aria-labelledby="rag-ai-heading"
      >
        <h2 className="dashboard-panel__heading" id="rag-ai-heading">
          🤖 Root Cause Analysis (RAG)
        </h2>

        <button
          className="ai-panel-btn rag-panel__action"
          onClick={analyzeRca}
          disabled={loadingRca}
        >
          {loadingRca ? "🤖 Analyzing..." : "🤖 Analyze Current System"}
        </button>

        {rcaResult && (
          <article className="rag-result">
            <h3 className="rag-result__title">Root Cause Analysis</h3>

            <div className="rag-result__section rag-anomaly">
              <div className="rag-anomaly__heading">
                <span className="rag-anomaly__badge">Analysis Context</span>
              </div>

              <table className="rag-metrics" aria-label="Detected anomaly metrics">
                <thead>
                  <tr>
                    <th scope="col">Metric</th>
                    <th scope="col">Value</th>
                  </tr>
                </thead>
                <tbody>
                  <tr className="rag-metric--cpu">
                    <th scope="row">CPU</th>
                    <td>
                      {rcaSnapshot?.cpu ?? formatMetric(metrics?.cpu)}
                      <span>%</span>
                    </td>
                  </tr>
                  <tr className="rag-metric--memory">
                    <th scope="row">Memory</th>
                    <td>
                      {rcaSnapshot?.memory ?? formatMetric(metrics?.memory)}
                      <span>%</span>
                    </td>
                  </tr>
                  <tr className="rag-metric--disk">
                    <th scope="row">Disk</th>
                    <td>
                      {rcaSnapshot?.disk ?? formatMetric(metrics?.disk)}
                      <span>%</span>
                    </td>
                  </tr>
                  <tr className="rag-metric--load">
                    <th scope="row">Load</th>
                    <td>{rcaSnapshot?.load ?? formatMetric(metrics?.load, 2)}</td>
                  </tr>
                </tbody>
              </table>
            </div>

            {rcaResult.matched_incidents?.length > 0 && (
              <div className="rag-result__section">
                <h4>Matched SOPs</h4>
                <ul className="rag-result__matches">
                  {rcaResult.matched_incidents.map((incident) => (
                    <li key={incident}>
                      {formatSopName(incident)}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="rag-result__section">
              <h4>Analysis</h4>
              <div className="rag-result__analysis">{rcaResult.analysis}</div>
            </div>
          </article>
        )}
      </section>

      <section
        className="dashboard-panel dashboard-panel--range"
        aria-label="History range and collection rates"
      >
        <h2 className="dashboard-panel__heading">History &amp; collection</h2>
        <div className="range-toolbar">
          <div className="range-controls">
            {TIME_RANGE_OPTIONS.map((option) => {
              let label = "7D";
              if (option === 1) label = "1H";
              if (option === 6) label = "6H";
              if (option === 24) label = "24H";
              if (option === 72) label = "3D";
              if (option === 168) label = "7D";

              return (
                <button
                  key={option}
                  className={timeRange === option ? "range-button active" : "range-button"}
                  onClick={() => setTimeRange(option)}
                  aria-pressed={timeRange === option}
                >
                  {label}
                </button>
              );
            })}
          </div>
          <div className="rate-summary">
            <article className="rate-item">
              <span className="rate-item__label">Data collection rate</span>
              <strong>1 / min</strong>
              <small>60-second interval</small>
            </article>
            <article className="rate-item rate-item--anomalies">
              <span className="rate-item__label">Anomaly detection</span>
              <strong>{periodAnomalies}</strong>
              <small>
                out of {history.length} records
              </small>
            </article>
          </div>
        </div>
        <p className="range-details">
          Showing {timeRange} hours <span aria-hidden="true">·</span> {history.length} records
        </p>
      </section>

      <AskAI api={API} timeRange={timeRange} />      
      <section className="dashboard-panel chart-panel chart-panel--cpu" aria-labelledby="cpu-history-heading">
        <h2 className="dashboard-panel__heading" id="cpu-history-heading">
          CPU History + Anomalies (Isolation Forest ML model)
        </h2>
        <div className="chart-panel__plot">
          <Line data={cpuChart} options={cpuChartOptions} />
        </div>
      </section>

      <section className="dashboard-panel chart-panel chart-panel--ram" aria-labelledby="ram-history-heading">
        <h2 className="dashboard-panel__heading" id="ram-history-heading">
          RAM History
        </h2>
        <div className="chart-panel__plot">
          <Line data={ramChart} options={ramChartOptions} />
        </div>
      </section>

      <section className="dashboard-panel chart-panel chart-panel--load" aria-labelledby="load-history-heading">
        <h2 className="dashboard-panel__heading" id="load-history-heading">
          LOAD History
        </h2>
        <div className="chart-panel__plot">
          <Line data={loadChart} options={loadChartOptions} />
        </div>
      </section>
      <section
        className="dashboard-panel chart-panel"
        aria-labelledby="network-history-heading"
      >
        <h2
          className="dashboard-panel__heading"
          id="network-history-heading"
        >
          Network Traffic
        </h2>

        <div className="chart-panel__plot">
          <Line
            data={networkChart}
            options={networkChartOptions}
          />
        </div>
      </section>
    </div>
  );
}
