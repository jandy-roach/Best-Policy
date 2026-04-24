import { useState } from "react";

const API_BASE_URL = "http://localhost:8000";

const initialForm = {
  name: "",
  age: "",
  lifestyle: "",
  conditions: "",
  income: "",
  city: "",
};

function UserPage() {
  const [formData, setFormData] = useState(initialForm);
  const [recommendation, setRecommendation] = useState(null);
  const [chatQuestion, setChatQuestion] = useState("");
  const [chatAnswer, setChatAnswer] = useState("");
  const [loadingRecommendation, setLoadingRecommendation] = useState(false);
  const [loadingChat, setLoadingChat] = useState(false);
  const [error, setError] = useState("");
  const [chatError, setChatError] = useState("");

  const handleFormChange = (event) => {
    const { name, value } = event.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleRecommendationSubmit = async (event) => {
    event.preventDefault();
    setLoadingRecommendation(true);
    setError("");

    try {
      const response = await fetch(`${API_BASE_URL}/recommend`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(formData),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to get recommendation.");
      }

      setRecommendation(data);
    } catch (err) {
      setRecommendation(null);
      setError(err.message || "Something went wrong.");
    } finally {
      setLoadingRecommendation(false);
    }
  };

  const handleChatSubmit = async (event) => {
    event.preventDefault();
    setLoadingChat(true);
    setChatError("");
    setChatAnswer("");

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ question: chatQuestion }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to get chat answer.");
      }

      setChatAnswer(data.answer || "No answer returned.");
    } catch (err) {
      setChatError(err.message || "Something went wrong.");
    } finally {
      setLoadingChat(false);
    }
  };

  const comparisonRows = recommendation?.comparison || [];
  const coverageDetails = recommendation?.coverage_details || {};

  return (
    <div className="page-stack">
      <section className="panel">
        <h2>User Profile</h2>
        <form className="stack" onSubmit={handleRecommendationSubmit}>
          <div className="field-grid">
            <label>
              <span>Name</span>
              <input type="text" name="name" value={formData.name} onChange={handleFormChange} required />
            </label>

            <label>
              <span>Age</span>
              <input type="number" name="age" value={formData.age} onChange={handleFormChange} required />
            </label>

            <label>
              <span>Lifestyle</span>
              <input type="text" name="lifestyle" value={formData.lifestyle} onChange={handleFormChange} required />
            </label>

            <label>
              <span>Conditions</span>
              <input
                type="text"
                name="conditions"
                value={formData.conditions}
                onChange={handleFormChange}
                required
              />
            </label>

            <label>
              <span>Income</span>
              <input type="text" name="income" value={formData.income} onChange={handleFormChange} required />
            </label>

            <label>
              <span>City</span>
              <input type="text" name="city" value={formData.city} onChange={handleFormChange} required />
            </label>
          </div>

          <button className="primary-button" type="submit" disabled={loadingRecommendation}>
            {loadingRecommendation ? "Loading..." : "Get Recommendation"}
          </button>
        </form>

        {error && <p className="error-text">{error}</p>}
      </section>

      {recommendation && (
        <section className="results-grid">
          <div className="panel">
            <h2>Comparison Table</h2>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Policy</th>
                    <th>Insurer</th>
                    <th>Premium</th>
                    <th>Coverage</th>
                    <th>Waiting Period</th>
                    <th>Score</th>
                  </tr>
                </thead>
                <tbody>
                  {comparisonRows.map((item, index) => (
                    <tr key={`${item.policy_name}-${index}`}>
                      <td>{item.policy_name}</td>
                      <td>{item.insurer}</td>
                      <td>{item.premium}</td>
                      <td>{item.coverage}</td>
                      <td>{item.waiting_period}</td>
                      <td>{item.score}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="panel">
            <h2>Coverage Details</h2>
            <div className="details-list">
              <div>
                <strong>Inclusions</strong>
                <p>{coverageDetails.inclusions}</p>
              </div>
              <div>
                <strong>Exclusions</strong>
                <p>{coverageDetails.exclusions}</p>
              </div>
              <div>
                <strong>Sub Limits</strong>
                <p>{coverageDetails.sub_limits}</p>
              </div>
              <div>
                <strong>Copay</strong>
                <p>{coverageDetails.copay}</p>
              </div>
              <div>
                <strong>Claim Type</strong>
                <p>{coverageDetails.claim_type}</p>
              </div>
            </div>
          </div>

          <div className="panel">
            <h2>Explanation</h2>
            <p className="body-copy">{recommendation.explanation}</p>
          </div>
        </section>
      )}

      <section className="panel">
        <h2>Quick Chat</h2>
        <form className="chat-row" onSubmit={handleChatSubmit}>
          <input
            type="text"
            placeholder="Ask about coverage, waiting period, or copay"
            value={chatQuestion}
            onChange={(event) => setChatQuestion(event.target.value)}
            required
          />
          <button className="primary-button" type="submit" disabled={loadingChat}>
            {loadingChat ? "Sending..." : "Send"}
          </button>
        </form>

        {chatError && <p className="error-text">{chatError}</p>}
        {chatAnswer && (
          <div className="chat-answer">
            <strong>Answer</strong>
            <p>{chatAnswer}</p>
          </div>
        )}
      </section>
    </div>
  );
}

export default UserPage;
