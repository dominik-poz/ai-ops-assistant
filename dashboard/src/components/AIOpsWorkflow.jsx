import { useEffect, useState } from "react";
import "./AIOpsWorkflow.css";

const STEPS = [
  {
    icon: "📊",
    title: "Monitor System Health Metrics",
    description: "Continuously collect infrastructure telemetry and operational signals",
  },
  {
    icon: "🚨",
    title: "Detect Issues Early",
    description: "Machine learning identifies unusual behavior before it impacts users",
  },
  {
    icon: "🧠",
    title: "Understand the Root Cause",
    description: "Use natural language to explore metrics, anomalies, and system behavior",
  },
  {
    icon: "✅",
    title: "Take Action Faster",
    description: "Receive recommendations powered by RAG to reduce troubleshooting time or automatically resolve issues",
  },
];

export default function AIOpsWorkflow() {
  const [activeStep, setActiveStep] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setActiveStep((prev) => (prev + 1) % STEPS.length);
    }, 2000);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="incident-flow">
      {STEPS.map((step, index) => (
        <div key={index}>
          <div
            className={`flow-step ${
              index <= activeStep ? "active" : ""
            }`}
          >
            <div className="flow-icon">
              {step.icon}
            </div>

            <div className="flow-content">
              <div className="flow-title">
                {step.title}
              </div>

              <div className="flow-description">
                {step.description}
              </div>
            </div>
          </div>

          {index < STEPS.length - 1 && (
            <div
              className={`flow-line ${
                index < activeStep ? "active" : ""
              }`}
            />
          )}
        </div>
      ))}
    </div>
  );
}