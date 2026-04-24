import { useState } from "react";

const API_BASE_URL = "http://localhost:8000";

const initialUpload = {
  policyName: "",
  insurer: "",
};

function AdminPage() {
  const [uploadData, setUploadData] = useState(initialUpload);
  const [policyFile, setPolicyFile] = useState(null);
  const [uploadMessage, setUploadMessage] = useState("");
  const [error, setError] = useState("");
  const [loadingUpload, setLoadingUpload] = useState(false);

  const handleUploadChange = (event) => {
    const { name, value } = event.target;
    setUploadData((prev) => ({ ...prev, [name]: value }));
  };

  const handleUploadSubmit = async (event) => {
    event.preventDefault();
    setLoadingUpload(true);
    setUploadMessage("");
    setError("");

    try {
      if (!policyFile) {
        throw new Error("Please choose a PDF file.");
      }

      const payload = new FormData();
      payload.append("file", policyFile);
      payload.append("policy_name", uploadData.policyName);
      payload.append("insurer", uploadData.insurer);

      const response = await fetch(`${API_BASE_URL}/upload-policy`, {
        method: "POST",
        body: payload,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to upload policy.");
      }

      setUploadMessage(data.message || "Policy uploaded successfully.");
      setUploadData(initialUpload);
      setPolicyFile(null);
      event.target.reset();
    } catch (err) {
      setUploadMessage("");
      setError(err.message || "Something went wrong.");
    } finally {
      setLoadingUpload(false);
    }
  };

  return (
    <div className="page-stack">
      <section className="panel">
        <h2>Upload Policy PDF</h2>
        <p className="section-intro">Add a policy document so the backend can use it for recommendations.</p>

        <form className="stack" onSubmit={handleUploadSubmit}>
          <div className="field-grid">
            <label>
              <span>Policy Name</span>
              <input
                type="text"
                name="policyName"
                value={uploadData.policyName}
                onChange={handleUploadChange}
                required
              />
            </label>

            <label>
              <span>Insurer</span>
              <input type="text" name="insurer" value={uploadData.insurer} onChange={handleUploadChange} required />
            </label>
          </div>

          <label>
            <span>PDF File</span>
            <input
              type="file"
              accept="application/pdf"
              onChange={(event) => setPolicyFile(event.target.files?.[0] || null)}
              required
            />
          </label>

          <button className="primary-button" type="submit" disabled={loadingUpload}>
            {loadingUpload ? "Uploading..." : "Upload Policy"}
          </button>
        </form>

        {uploadMessage && <p className="success-text">{uploadMessage}</p>}
        {error && <p className="error-text">{error}</p>}
      </section>
    </div>
  );
}

export default AdminPage;
