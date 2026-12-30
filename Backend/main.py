from datetime import datetime, timezone
from pathlib import Path
import json
import os

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI
from fastapi.responses import FileResponse
from google import genai
from pydantic import BaseModel
from pymongo import MongoClient
from sentence_transformers import SentenceTransformer

app = FastAPI(title="Student Study Assistant", version="1.0")
project_dir = Path(__file__).resolve().parent.parent

grade_model = joblib.load(project_dir / "Models" / "final_grade_model.joblib")
vector_dir = project_dir / "Data" / "vector_store"
embeddings = np.load(vector_dir / "embeddings.npy")
with open(vector_dir / "chunks.json", encoding="utf-8") as f:
    chunks = json.load(f)
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

# Set MONGODB_URL to the Compose database address when running in Docker.
mongo_client = MongoClient(os.environ.get("MONGODB_URL", "mongodb://localhost:27017"))
plans_collection = mongo_client["study_assistant"]["study_plans"]


class StudentInput(BaseModel):
    G1: int
    G2: int
    failures: int
    studytime: int
    age: int
    school: str


class RetrievalInput(BaseModel):
    question: str


class AgentInput(BaseModel):
    request: str
    student: StudentInput | None = None
    save_requested: bool = False


@app.get("/")
def home():
    return {"message": "Student Study Assistant API is running"}


@app.post("/predict")
def predict(student: StudentInput):
    input_df = pd.DataFrame([student.model_dump()])
    prediction = grade_model.predict(input_df)[0]
    return {"predicted_grade": round(float(prediction), 2), "max_grade": 20}


@app.post("/retrieve")
def retrieve(data: RetrievalInput):
    query_vector = embedding_model.encode(
        data.question, convert_to_numpy=True, normalize_embeddings=True
    )
    scores = embeddings @ query_vector
    indices = np.argsort(scores)[::-1][:3]
    return {
        "results": [
            {
                "source": chunks[i]["source"],
                "page": chunks[i]["page"],
                "text": chunks[i]["text"],
                "score": float(scores[i]),
            }
            for i in indices
        ]
    }


@app.post("/ask")
def ask(data: RetrievalInput):
    results = retrieve(data)["results"]
    context = [
        {"source": r["source"], "page": r["page"], "text": r["text"]}
        for r in results
    ]
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=(
            "Answer using only the supplied context. "
            "Cite the source filename and page number. "
            "If evidence is insufficient, say so.\n\n"
            f"Context: {json.dumps(context, ensure_ascii=False)}\n"
            f"Question: {data.question}"
        ),
    )
    return {
        "answer": response.text,
        "sources": [
            {"source": r["source"], "page": r["page"]} for r in results
        ],
    }


def save_study_plan(grade, recommendation):
    record = {
        "predicted_grade": grade,
        "recommendation": recommendation,
        "created_at": datetime.now(timezone.utc),
    }
    return str(plans_collection.insert_one(record).inserted_id)


@app.post("/agent")
def agent(data: AgentInput):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=(
            "Select the tools needed for the request. "
            "Return JSON booleans: prediction, retrieval, save. "
            "Set save to true only if explicitly requested.\n"
            f"Request: {data.request}"
        ),
        config={"response_mime_type": "application/json"},
    )
    plan = json.loads(response.text)
    result = {"plan": plan}

    if plan["prediction"]:
        if data.student is None:
            return {"error": "Student data is required."}
        result["predicted_grade"] = predict(data.student)["predicted_grade"]

    if plan["retrieval"]:
        result["guidance"] = ask(
            RetrievalInput(question="How can students revise maths effectively?")
        )

    if plan["save"] and data.save_requested:
        if "guidance" not in result:
            return {"error": "A study recommendation is required before saving."}
        result["saved_id"] = save_study_plan(
            result.get("predicted_grade"), result["guidance"]["answer"]
        )

    return result


# Keep the local HTML preview available when running outside Docker.
@app.get("/ui")
def frontend():
    return FileResponse(project_dir / "Frontend" / "index.html")
