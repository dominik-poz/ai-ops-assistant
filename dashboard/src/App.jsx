import { useEffect, useState } from "react";
import axios from "axios";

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

  function getStatusColor(status) {

    if (!status) return "#808080";

    status = status.toLowerCase();

    if (status === "healthy")
      return "#22c55e";

    if (status === "warning")
      return "#f59e0b";

    if (status === "critical")
      return "#ef4444";

    return "#808080";
  }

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

  function cardStyle(color) {

    return {
      backgroundColor: color,
      color: "white",
      borderRadius: "12px",
      width: "150px",
      padding: "12px",
      textAlign: "center"
    };
  }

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
        AI Cloud Operations Assistant
      </h1>

      <div
        style={{
          background:
            getStatusColor(
              health?.status
            ),

          color: "white",

          borderRadius: "20px",

          padding: "25px",

          marginTop: "20px",

          marginBottom: "20px",

          textAlign: "center",

          boxShadow:
            "0 8px 20px rgba(0,0,0,0.15)"
        }}
      >

        <div
          style={{
            fontSize: "60px"
          }}
        >
          🖥️
        </div>

        <div
          style={{
            fontSize: "18px"
          }}
        >
          Virtual Machine Health
        </div>

        <div
          style={{
            fontSize: "42px",
            fontWeight: "bold",
            marginTop: "10px"
          }}
        >
          {(health?.status || "loading")
            .toUpperCase()}
        </div>

        <div
          style={{
            marginTop: "15px",
            display: "flex",
            justifyContent: "center",
            gap: "15px",
            flexWrap: "wrap"
          }}
        >
          <span>CPU {metrics?.cpu || 0}%</span>
          <span>RAM {metrics?.memory || 0}%</span>
          <span>LOAD {metrics?.load || 0}</span>
          <span>DISK {metrics?.disk || 0}%</span>
        </div>

      </div>

      <div
        style={{
          display: "flex",
          gap: "10px",
          flexWrap: "wrap",
          justifyContent: "center"
        }}
      >

        <div style={cardStyle("#2563eb")}>
          <h3>CPU</h3>
          <h2>{metrics?.cpu || 0}%</h2>
        </div>

        <div style={cardStyle("#16a34a")}>
          <h3>RAM</h3>
          <h2>{metrics?.memory || 0}%</h2>
        </div>

        <div style={cardStyle("#9333ea")}>
          <h3>LOAD</h3>
          <h2>{metrics?.load || 0}</h2>
        </div>

        <div style={cardStyle("#ea580c")}>
          <h3>DISK</h3>
          <h2>{metrics?.disk || 0}%</h2>
        </div>

        <div style={cardStyle("#dc2626")}>
          <h3>ALERTS</h3>
          <h2>{anomalies?.anomalies || 0}</h2>
        </div>

      </div>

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
        <button onClick={() => setTimeRange(720)}>30D</button>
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
