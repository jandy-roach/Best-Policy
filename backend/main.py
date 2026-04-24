import json
import os
import re
from typing import Any, Dict, List

import fitz  # PyMuPDF
import google.generativeai as genai
from google.api_core.exceptions import GoogleAPICallError, NotFound, ResourceExhausted
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import BaseModel


load_dotenv()


def mask_api_key(value: str | None) -> str:
    if not value:
        return "None"
    if len(value) <= 8:
        return value
    return f"{value[:4]}...{value[-4:]}"


print("AIML API KEY:", mask_api_key(os.getenv("AIML_API_KEY")))


app = FastAPI(title="AI Health Insurance Recommendation API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


CHUNK_SIZE = 500
CHUNK_OVERLAP = 75
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "models/gemini-2.0-flash")


document_store: List[Dict[str, Any]] = []


class RecommendationRequest(BaseModel):
    name: str
    age: str
    lifestyle: str
    conditions: str
    income: str
    city: str


class ChatRequest(BaseModel):
    question: str


def get_gemini_model() -> genai.GenerativeModel:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not set. Add it to your environment before calling LLM endpoints.",
        )
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(GEMINI_MODEL)


def extract_pdf_text(file_bytes: bytes) -> str:
    try:
        text_parts: List[str] = []
        with fitz.open(stream=file_bytes, filetype="pdf") as pdf:
            for page in pdf:
                text_parts.append(page.get_text("text"))
        text = "\n".join(text_parts)
        return clean_text(text)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse PDF: {exc}") from exc


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def split_text_into_chunks(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    if not text:
        return []

    chunks: List[str] = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == text_length:
            break
        start = max(end - overlap, start + 1)

    return chunks


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z0-9]+", text.lower())


def build_profile_query(profile: RecommendationRequest) -> str:
    return (
        f"Health insurance recommendation for {profile.name}, age {profile.age}, "
        f"lifestyle {profile.lifestyle}, conditions {profile.conditions}, "
        f"income {profile.income}, city {profile.city}."
    )


def retrieve_chunks(query: str, top_k: int = 6) -> List[Dict[str, Any]]:
    query_tokens = set(tokenize(query))
    if not query_tokens:
        return []

    scored_chunks: List[Dict[str, Any]] = []

    for item in document_store:
        content_tokens = set(tokenize(item["text"]))
        overlap = query_tokens.intersection(content_tokens)
        score = len(overlap)
        if score > 0:
            scored_chunks.append({**item, "retrieval_score": score})

    scored_chunks.sort(
        key=lambda chunk: (
            chunk["retrieval_score"],
            chunk["policy_name"],
            chunk["chunk_index"],
        ),
        reverse=True,
    )

    return scored_chunks[:top_k]


def format_chunks_for_prompt(chunks: List[Dict[str, Any]]) -> str:
    if not chunks:
        return "No relevant chunks found in uploaded documents."

    lines: List[str] = []
    for chunk in chunks:
        lines.append(
            (
                f"Policy: {chunk['policy_name']}\n"
                f"Insurer: {chunk['insurer']}\n"
                f"Chunk Index: {chunk['chunk_index']}\n"
                f"Content: {chunk['text']}"
            )
        )

    return "\n\n---\n\n".join(lines)


def extract_json_from_text(text: str) -> Dict[str, Any]:
    cleaned = text.strip()

    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass

    raise HTTPException(
        status_code=500,
        detail=f"Gemini did not return valid JSON. Raw response: {text}",
    )


def call_llm_json(system_prompt: str, user_prompt: str) -> Dict[str, Any]:
    model = get_gemini_model()
    full_prompt = f"{system_prompt}\n\n{user_prompt}"
    try:
        response = model.generate_content(full_prompt)
    except ResourceExhausted as exc:
        raise HTTPException(
            status_code=429,
            detail=f"Gemini quota exceeded: {exc}",
        ) from exc
    except NotFound as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini model not available: {exc}",
        ) from exc
    except GoogleAPICallError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini API request failed: {exc}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected Gemini error: {exc}",
        ) from exc
    text = getattr(response, "text", "") or ""
    return extract_json_from_text(text)


def call_llm_text(system_prompt: str, user_prompt: str) -> str:
    model = get_gemini_model()
    full_prompt = f"{system_prompt}\n\n{user_prompt}"
    try:
        response = model.generate_content(full_prompt)
    except ResourceExhausted as exc:
        raise HTTPException(
            status_code=429,
            detail=f"Gemini quota exceeded: {exc}",
        ) from exc
    except NotFound as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini model not available: {exc}",
        ) from exc
    except GoogleAPICallError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini API request failed: {exc}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected Gemini error: {exc}",
        ) from exc
    return (getattr(response, "text", "") or "").strip()


@app.get("/")
def root() -> Dict[str, str]:
    return {"message": "Health insurance recommendation backend is running."}


@app.post("/upload-policy")
async def upload_policy(
    file: UploadFile = File(...),
    policy_name: str = Form(...),
    insurer: str = Form(...),
) -> Dict[str, Any]:
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    file_bytes = await file.read()
    extracted_text = extract_pdf_text(file_bytes)
    chunks = split_text_into_chunks(extracted_text)

    if not chunks:
        raise HTTPException(status_code=400, detail="No readable text found in the PDF.")

    added_chunks = 0
    for chunk_index, chunk in enumerate(chunks):
        document_store.append(
            {
                "policy_name": policy_name,
                "insurer": insurer,
                "chunk_index": chunk_index,
                "text": chunk,
            }
        )
        added_chunks += 1

    return {
        "message": "Policy uploaded and indexed successfully.",
        "policy_name": policy_name,
        "insurer": insurer,
        "chunks_added": added_chunks,
        "total_chunks_in_store": len(document_store),
    }


@app.post("/recommend")
def recommend(payload: RecommendationRequest) -> Dict[str, Any]:
    if not document_store:
        raise HTTPException(status_code=400, detail="No policy documents uploaded yet.")

    query = build_profile_query(payload)
    retrieved_chunks = retrieve_chunks(query)
    chunk_texts = [chunk["text"] for chunk in retrieved_chunks]

    def extract_value(chunks: List[str], keywords: List[str], patterns: List[str]) -> str:
        for chunk in chunks:
            lower_chunk = chunk.lower()
            if not any(keyword in lower_chunk for keyword in keywords):
                continue
            for pattern in patterns:
                match = re.search(pattern, chunk, re.IGNORECASE)
                if match:
                    return match.group(1).strip(" .,:;")
        return "Not found in uploaded documents"

    coverage = extract_value(
        chunk_texts,
        ["coverage", "sum insured"],
        [
            r"coverage\s*(?:of|is)?\s*((?:₹|rs\.?|inr)\s*[0-9,]+(?:\s*(?:lakh|lakhs|crore|crores|million|billion))?)",
            r"sum insured\s*(?:of|is)?\s*((?:₹|rs\.?|inr)\s*[0-9,]+(?:\s*(?:lakh|lakhs|crore|crores|million|billion))?)",
        ],
    )

    waiting_period = extract_value(
        chunk_texts,
        ["waiting period"],
        [
            r"waiting period(?:\s*for\s*[A-Za-z\s]+)?\s*(?:is|of)?\s*([0-9]+\s*(?:day|days|month|months|year|years))",
        ],
    )

    copay = extract_value(
        chunk_texts,
        ["copay", "co-pay", "co pay"],
        [
            r"copay\s*(?:is|of)?\s*([0-9]+\s*%)",
            r"co-?pay\s*(?:is|of)?\s*([0-9]+\s*%)",
        ],
    )

    premium = extract_value(
        chunk_texts,
        ["premium"],
        [
            r"premium\s*(?:is|of)?\s*((?:₹|rs\.?|inr)\s*[0-9,]+(?:\s*(?:per year|annual|yearly))?)",
        ],
    )
    if premium == "Not found in uploaded documents":
        premium = "Not found"

    inclusions = extract_value(
        chunk_texts,
        ["inclusion", "covers", "covered"],
        [r"inclusions?\s*(?:are|include)?\s*([A-Za-z0-9,\- ]+)"],
    )
    exclusions = extract_value(
        chunk_texts,
        ["exclusion", "not covered"],
        [r"exclusions?\s*(?:are|include)?\s*([A-Za-z0-9,\- ]+)"],
    )
    sub_limits = extract_value(
        chunk_texts,
        ["sub-limit", "sub limit", "room rent"],
        [r"sub-?limits?\s*(?:are|include)?\s*([A-Za-z0-9,\-% ]+)"],
    )
    claim_type = extract_value(
        chunk_texts,
        ["claim type", "cashless", "reimbursement"],
        [r"claim type\s*(?:is|of)?\s*([A-Za-z0-9,\- ]+)"],
    )

    policy_name = retrieved_chunks[0]["policy_name"] if retrieved_chunks else "Uploaded Policy"
    insurer = retrieved_chunks[0]["insurer"] if retrieved_chunks else "User Upload"

    explanation = (
        f"Based on your age {payload.age}, condition {payload.conditions}, and income {payload.income}, "
        f"this policy is suitable because it uses details found in the uploaded document for your needs. "
        f"It shows coverage of {coverage}, a waiting period of {waiting_period}, and a co-pay of {copay}. "
        f"For someone in {payload.city} with a {payload.lifestyle} lifestyle, this gives a simple starting point "
        f"to compare protection, costs, and claim convenience using the uploaded document only."
    )

    return {
        "comparison": [
            {
                "policy_name": policy_name,
                "insurer": insurer,
                "premium": premium,
                "coverage": coverage if coverage != "Not found in uploaded documents" else "Not found",
                "waiting_period": waiting_period if waiting_period != "Not found in uploaded documents" else "Not found",
                "key_benefit": "Basic coverage",
                "score": "7/10",
            }
        ],
        "coverage_details": {
            "inclusions": inclusions,
            "exclusions": exclusions,
            "sub_limits": sub_limits,
            "copay": copay,
            "claim_type": claim_type,
        },
        "explanation": explanation,
    }


@app.post("/chat")
def chat(payload: ChatRequest) -> Dict[str, Any]:
    if not document_store:
        raise HTTPException(status_code=400, detail="No policy documents uploaded yet.")

    retrieved_chunks = retrieve_chunks(payload.question)
    chunk_context = format_chunks_for_prompt(retrieved_chunks)

    system_prompt = (
        "You are a helpful insurance document assistant. "
        "Answer only from the retrieved chunks. "
        "If the answer is missing, say 'Not found in uploaded documents'. "
        "Keep the response simple and concise."
    )
    user_prompt = (
        f"Question: {payload.question}\n\n"
        f"Retrieved policy chunks:\n{chunk_context}\n\n"
        "Answer the question in plain text."
    )

    answer = call_llm_text(system_prompt, user_prompt)

    return {"answer": answer}


@app.get("/policies")
def list_uploaded_policies() -> Dict[str, Any]:
    policies: Dict[str, Dict[str, Any]] = {}
    for item in document_store:
        key = f"{item['policy_name']}::{item['insurer']}"
        if key not in policies:
            policies[key] = {
                "policy_name": item["policy_name"],
                "insurer": item["insurer"],
                "chunk_count": 0,
            }
        policies[key]["chunk_count"] += 1

    return {"policies": list(policies.values()), "total_chunks": len(document_store)}
