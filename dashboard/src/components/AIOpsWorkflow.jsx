import { useEffect, useState } from "react";
import "./AIOpsWorkflow.css";

const STEPS = [
  {
    icon: "📊",
    title: "Infrastructure Metrics",
    description: "CPU • Memory • Disk • Load • Processes",
  },
  {
    icon: "🚨",
    title: "ML Anomaly Detection",
    description: "Isolation Forest flagged unusual activity",
  },
  {
    icon: "🧠",
    title: "Root Cause Analysis",
    description: "Retrieval Augmented Generation (RAG) + SOP Search",
  },
  {
    icon: "📚",
    title: "AI Investigation",
    description: "Llama 3.2 reasoning on logs and metrics",
  },
  {
    icon: "✅",
    title: "Recommendation",
    description: "Restart affected service and monitor",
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