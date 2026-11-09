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
  Legend
);

export default function App() {

  const API = "http://89.168.126.166:8080";

  const [timeRange, setTimeRange] = useState(24);

  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [anomalies, setAnomalies] = useState(null);
  const [history, setHistory] = useState([]);
  const [latestAnomalies, setLatestAnomalies] = useState([]);

  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");

  async function askAI() {

    try {

      const response =
        await axios.get(
          `${API}/ask?question=${encodeURIComponent(question)}`
        );

      setAnswer(
        response.data.answer
      );

    } catch (err) {

      console.error(err);

      setAnswer(
        "Unable to contact AI service."
      );
    }
  }

  async function loadData() {

    try {

      const healthRes =
        await axios.get(`${API}/health`);

      const metricsRes =
        await axios.get(`${API}/metrics/latest`);

      const anomaliesRes =
        await axios.get(`${API}/anomalies/count`);

      const historyRes =
        await axios.get(
          `${API}/metrics/history_by_hours?hours=${timeRange}`
        );

      const latestAnomaliesRes =
        await axios.get(
          `${API}/anomalies?limit=20`
        );

      setHealth(healthRes.data);
      setMetrics(metricsRes.data);
      setAnomalies(anomaliesRes.data);

      setHistory(historyRes.data);

      setLatestAnomalies(
        latestAnomaliesRes.data
      );

    } catch (err) {

      console.error(err);

    }
  }

  useEffect(() => {

    loadData();

    const timer =
      setInterval(
        loadData,
        5000
      );

    return () =>
      clearInterval(timer);

  }, [timeRange]);

  const anomalyTimes =
    latestAnomalies.map(
      a => a.timestamp
    );

  const labels =
    history.map(item =>
      item.timestamp
        ? item.timestamp.substring(5, 16)
        : ""
    );

  const cpuChart = {

    labels,

    datasets: [

      {
        label: "CPU %",
        data: history.map(
          item => item.cpu
        ),
        borderColor: "#2563eb",
        backgroundColor:
          "rgba(37,99,235,0.2)",
        tension: 0.3
      },

      {
        label: "Anomalies",

        data: history.map(item => {

          if (
            anomalyTimes.includes(
              item.timestamp
            )
          ) {
            return item.cpu;
          }

          return null;
        }),

        borderColor: "#dc2626",
        backgroundColor: "#dc2626",

        pointRadius: 8,
        pointHoverRadius: 10,
        showLine: false

      }

    ]
  };

  const ramChart = {

    labels,

    datasets: [

      {
        label: "RAM %",
        data:
          history.map(
            item => item.memory
          ),

        borderColor: "#16a34a",
        backgroundColor:
          "rgba(22,163,74,0.2)",

        tension: 0.3

      }

    ]
  };

  const loadChart = {

    labels,

    datasets: [

      {
        label: "LOAD",
        data:
          history.map(
            item => item.load
          ),

        borderColor: "#9333ea",
        backgroundColor:
          "rgba(147,51,234,0.2)",

        tension: 0.3

      }

    ]
  };

  return (

    <div
      style={{
        fontFamily: "Arial",
        padding: "12px",
        maxWidth: "1400px",
        margin: "0 auto"
      }}
    >

      <h1
        style={{
          textAlign: "center"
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
          <span className="health-card__icon" aria-hidden="true">⌘</span>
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
          <div className="metric-card__value">{metrics?.cpu || 0}<span>%</span></div>
          <div className="metric-card__caption">Processor usage</div>
        </article>
        <article className="metric-card metric-card--ram">
          <div className="metric-card__label">RAM</div>
          <div className="metric-card__value">{metrics?.memory || 0}<span>%</span></div>
          <div className="metric-card__caption">Memory usage</div>
        </article>
        <article className="metric-card metric-card--load">
          <div className="metric-card__label">LOAD</div>
          <div className="metric-card__value">{metrics?.load || 0}</div>
          <div className="metric-card__caption">System load</div>
        </article>
        <article className="metric-card metric-card--disk">
          <div className="metric-card__label">DISK</div>
          <div className="metric-card__value">{metrics?.disk || 0}<span>%</span></div>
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
          flexWrap: "wrap"
        }}
      >
        <button onClick={() => setTimeRange(1)}>1H</button>
        <button onClick={() => setTimeRange(6)}>6H</button>
        <button onClick={() => setTimeRange(24)}>24H</button>
        <button onClick={() => setTimeRange(168)}>7D</button>
        <button onClick={() => setTimeRange(336)}>14D</button>
      </div>

      <div
        style={{
          textAlign: "center",
          marginTop: "10px",
          fontWeight: "bold"
        }}
      >
        Range: {timeRange}h |
        Records: {history.length}
      </div>

      <div
        style={{
          background: "white",
          marginTop: "20px",
          padding: "20px",
          borderRadius: "10px"
        }}
      >

        <h2>🤖 Ask AI</h2>

        <div
          style={{
            display: "flex",
            gap: "10px",
            flexWrap: "wrap"
          }}
        >

          <input
            type="text"
            value={question}
            placeholder="cpu, anomalies, health, summary 24h"
            onChange={(e) =>
              setQuestion(
                e.target.value
              )
            }
            style={{
              flex: 1,
              minWidth: "250px",
              padding: "10px"
            }}
          />

          <button
            onClick={askAI}
          >
            Ask
          </button>

        </div>

        <div
          style={{
            marginTop: "15px",
            padding: "15px",
            background: "#f3f4f6",
            borderRadius: "8px"
          }}
        >
          {answer ||
            "Try cpu, anomalies, health or summary 24h"}
        </div>
        <h2>CPU History + Anomalies</h2>
        <Line data={cpuChart} />
      </div>

      <div
        style={{
          background: "white",
          marginTop: "20px",
          padding: "20px",
          borderRadius: "10px"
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
          borderRadius: "10px"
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
          borderRadius: "10px"
        }}
      >


      </div>

    </div>
  );
}
