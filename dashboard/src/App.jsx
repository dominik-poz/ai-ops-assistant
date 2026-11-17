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

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
);

export default function App() {
  // API base URL and polling settings.
  const API = "http://89.168.126.166:8080";
  const TIME_RANGE_OPTIONS = [1, 6, 24, 168];

  const [timeRange, setTimeRange] = useState(24);

  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [anomalies, setAnomalies] = useState(null);
  const [history, setHistory] = useState([]);
  const [latestAnomalies, setLatestAnomalies] = useState([]);

  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);

  // Fetch the AI response for a user query.
  async function askAI() {
    try {
      setLoading(true);

      const response = await axios.get(
        `${API}/ask?question=${encodeURIComponent(question)}`,
      );

      setAnswer(response.data.answer);
    } catch (err) {
      console.error(err);
      setAnswer("Unable to contact AI service.");
    } finally {
      setLoading(false);
    }
  }

  // Load the latest health, metric and anomaly data for the selected time window.
  async function loadData() {
    try {
      const [
        healthRes,
        metricsRes,
        anomaliesRes,
        historyRes,
        latestAnomaliesRes,
      ] = await Promise.all([
        axios.get(`${API}/health`),
        axios.get(`${API}/metrics/latest`),
        axios.get(`${API}/anomalies/count`),
        axios.get(`${API}/metrics/history_by_hours?hours=${timeRange}`),
        axios.get(`${API}/anomalies?limit=20`),
      ]);

      setHealth(healthRes.data);
      setMetrics(metricsRes.data);
      setAnomalies(anomaliesRes.data);
      setHistory(historyRes.data);
      setLatestAnomalies(latestAnomaliesRes.data);
    } catch (err) {
      console.error(err);
    }
  }

  useEffect(() => {
    loadData();

    const timer = setInterval(loadData, 5000);
    return () => clearInterval(timer);
  }, [timeRange]);

  // Build the chart label list and anomaly marker lookup.
  const anomalyTimes = latestAnomalies.map((item) => item.timestamp);
  const labels = history.map((item) =>
    item.timestamp ? item.timestamp.substring(5, 16) : "",
  );

  const createLineSeries = (
    label,
    key,
    color,
    fillColor,
    extraOptions = {},
  ) => ({
    label,
    data: history.map((item) => item[key]),
    borderColor: color,
    backgroundColor: fillColor,
    tension: 0.3,
    ...extraOptions,
  });

  const cpuChart = {
    labels,
    datasets: [
      createLineSeries("CPU %", "cpu", "#2563eb", "rgba(37,99,235,0.2)"),
      {
        label: "Anomalies",
        data: history.map((item) =>
          anomalyTimes.includes(item.timestamp) ? item.cpu : null,
        ),
        borderColor: "#dc2626",
        backgroundColor: "#dc2626",
        pointRadius: 8,
        pointHoverRadius: 10,
        showLine: false,
      },
    ],
  };

  const ramChart = {
    labels,
    datasets: [
      createLineSeries("RAM %", "memory", "#16a34a", "rgba(22,163,74,0.2)"),
    ],
  };

  const loadChart = {
    labels,
    datasets: [
      createLineSeries("LOAD", "load", "#9333ea", "rgba(147,51,234,0.2)"),
    ],
  };

  return (
    <div
      style={{
        fontFamily: "Arial",
        padding: "12px",
        maxWidth: "1400px",
        margin: "0 auto",
      }}
    >
      <h1
        style={{
          textAlign: "center",
        }}
      >
        AI Cloud Operations Assistant by Dom
      </h1>

      <section
        className="health-card"
        data-status={health?.status?.toLowerCase() || "loading"}
        aria-label="Virtual Machine Health"
      >
        <div className="health-card__identity">
          <span className="health-card__icon" aria-hidden="true">
            ⌘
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
            {metrics?.load.toFixed(2) || 0}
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
          <div className="metric-card__label">ALERTS</div>
          <div className="metric-card__value">{anomalies?.anomalies || 0}</div>
          <div className="metric-card__caption">Detected anomalies</div>
        </article>
      </section>

      <div
        style={{
          marginTop: "20px",
          display: "flex",
          justifyContent: "center",
          gap: "8px",
          flexWrap: "wrap",
        }}
      >
        {TIME_RANGE_OPTIONS.map((option) => {
          let label = "7D";
          if (option === 1) label = "1H";
          if (option === 6) label = "6H";
          if (option === 24) label = "24H";

          return (
            <button key={option} onClick={() => setTimeRange(option)}>
              {label}
            </button>
          );
        })}
      </div>

      <div
        style={{
          textAlign: "center",
          marginTop: "10px",
          fontWeight: "bold",
        }}
      >
        Range: {timeRange}h | Records: {history.length}
      </div>

      <div
        style={{
          background: "white",
          marginTop: "20px",
          padding: "20px",
          borderRadius: "10px",
        }}
      >
        <h2>🤖 Ask AI</h2>

        <div
          style={{
            display: "flex",
            gap: "10px",
            flexWrap: "wrap",
          }}
        >
          <input
            type="text"
            value={question}
            placeholder="Ask AI about CPU, anomalies, health, etc..."
            onChange={(e) => setQuestion(e.target.value)}
            style={{
              flex: 1,
              minWidth: "250px",
              padding: "10px",
            }}
          />

          <button onClick={askAI} disabled={loading}>
            {loading ? "🤖 Ask AI..." : "🤖 Ask AI"}
          </button>
        </div>

        <div
          style={{
            marginTop: "15px",
            padding: "15px",
            background: "#f3f4f6",
            borderRadius: "8px",
          }}
        >
          {answer && <div className="ai-answer">{answer}</div>}
        </div>

        <h2>CPU History + Anomalies</h2>
        <Line data={cpuChart} />
      </div>

      <div
        style={{
          background: "white",
          marginTop: "20px",
          padding: "20px",
          borderRadius: "10px",
        }}
      >
        <h2>RAM History</h2>
        <Line data={ramChart} />
      </div>

      <div
        style={{
          background: "white",
          marginTop: "20px",
          padding: "20px",
          borderRadius: "10px",
        }}
      >
        <h2>LOAD History</h2>
        <Line data={loadChart} />
      </div>

      <div
        style={{
          background: "white",
          marginTop: "20px",
          padding: "20px",
          borderRadius: "10px",
        }}
      ></div>
    </div>
  );
}
