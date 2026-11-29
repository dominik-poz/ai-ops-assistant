import { useState } from "react";
import axios from "axios";

export default function AskAI({ api, timeRange }) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);

  async function askAI() {
    if (!question.trim()) {
      setAnswer("Please enter a question.");
      return;
    }

    try {
      setLoading(true);

      const response = await axios.get(`${api}/ask`, {
        params: {
          question,
          hours: timeRange,
        },
      });

      setAnswer(response.data.answer);
    } catch (err) {
      console.error(err);

      if (err.response?.status === 422) {
        setAnswer("Invalid question.");
      } else {
        setAnswer("Unable to contact AI service.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <section
      className="dashboard-panel ai-panel"
      aria-labelledby="ask-ai-heading"
    >
      <h2
        className="dashboard-panel__heading"
        id="ask-ai-heading"
      >
        🤖 Ask AI (Llama 3.2 by Ollama)
      </h2>

      <p className="ai-context">
        AI answers are based on the selected time range:
        <strong> {timeRange}h</strong>.
      </p>

      <div className="ai-input-row">
        <input
          type="text"
          value={question}
          placeholder="Ask AI about CPU, anomalies, health, network traffic, etc..."
          onChange={(e) => setQuestion(e.target.value)}
        />

        <button
          className="ai-panel-btn rag-panel__action"
          onClick={askAI}
          disabled={loading || !question.trim()}
        >
          {loading ? "🤖 Processing..." : "🤖 Ask AI"}
        </button>
      </div>

      {answer && (
        <div className="ai-answer">
          {answer}
        </div>
      )}
    </section>
  );
}