# AI-Powered Health Insurance Recommendation System

## 📌 Overview

This project helps users choose the most suitable health insurance policy based on their profile.
It focuses on **explaining why a policy fits**, not just listing options.

---

## 🧠 Approach

The system uses a **RAG-inspired flow**:

* Admin uploads policy PDFs
* Documents are split into chunks
* User submits profile
* Relevant data is retrieved
* Recommendation is generated using:

  * user inputs
  * document data

---

## ⚙️ Tech Stack

* **Backend:** FastAPI, PyMuPDF
* **Frontend:** React (Vite), basic CSS
* **Storage:** In-memory (for simplicity)

---

## 🚀 Features

### User

* Fill profile (age, lifestyle, conditions, income, city)
* Get:

  * Comparison table
  * Coverage details
  * Explanation

### Admin

* Upload policy PDFs

---

## 📊 Recommendation Logic

* Extract key details (coverage, waiting period, co-pay) from documents
* Match with user profile
* Generate explanation using retrieved data

---

## ⚠️ Challenges & Decisions

* Faced API limits (Gemini, Hugging Face)
* Shifted to **document-grounded logic instead of relying fully on external AI**
* Focused on **stability, correctness, and explainability**

---

## 📌 Limitations

* Basic UI
* Limited policy comparison (based on uploaded data)
* No authentication

---

## ▶️ Run Project

### Backend

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend

```bash
npm install
npm run dev
```

---

## 🏁 Note

The system prioritizes **clear, grounded recommendations** over complex AI usage, ensuring reliable and explainable outputs.
