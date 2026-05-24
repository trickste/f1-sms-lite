import json
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from app.categorizer import categorize_sms
from app.extractor import extract_transaction_fields
from app.metrics import timed_call
from app.observability import build_summary, record_prediction, reset_metrics
from app.dashboard import DASHBOARD_HTML
from app.model_loader import get_model_version, is_model_available, unload_model_artifacts
from app.schemas import BatchSMSRequest, FeedbackRequest, SMSRequest
from app.model_registry import activate_model_run, get_active_model_metadata, list_model_runs, model_comparison

BASE_DIR = Path(__file__).resolve().parents[1]
FEEDBACK_PATH = BASE_DIR / "data" / "feedback.jsonl"

app = FastAPI(
    title="F1-SMS-Lite",
    description="Cost-aware transaction extraction and categorisation from noisy SMS data.",
    version="1.0.0",
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/model/info")
def model_info():
    return {
        "model_version": get_model_version(),
        "model_available": is_model_available(),
        "model_type": "TF-IDF + Logistic Regression",
        "routing_paths": ["rule_filter", "rule", "model", "fallback"],
        "confidence_threshold": 0.60,
    }




@app.get("/model/active")
def active_model():
    return get_active_model_metadata()


@app.get("/model/registry")
def model_registry():
    return {"runs": list_model_runs()}


@app.get("/model/compare")
def compare_models():
    return model_comparison()


@app.post("/model/activate/{run_id}")
def activate_model(run_id: str):
    active = activate_model_run(run_id)
    unload_model_artifacts()
    return {"status": "activated", "active_model": active}

@app.post("/sms/parse")
def parse_sms(payload: SMSRequest):
    return extract_transaction_fields(payload.text, payload.sender)


@app.post("/sms/categorize")
def categorize(payload: SMSRequest):
    result = timed_call(categorize_sms, payload.sender, payload.text)
    record_prediction(result)
    return result


@app.post("/sms/categorize/batch")
def categorize_batch(payload: BatchSMSRequest):
    results = [timed_call(categorize_sms, msg.sender, msg.text) for msg in payload.messages]
    for result in results:
        record_prediction(result)
    total_cost = round(sum(item.get("estimated_cost_units", 0) for item in results), 3)
    return {"count": len(results), "total_estimated_cost_units": total_cost, "results": results}


@app.post("/feedback")
def feedback(payload: FeedbackRequest):
    FEEDBACK_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "sender": payload.sender,
        "text": payload.text,
        "predicted_category": payload.predicted_category,
        "corrected_category": payload.corrected_category,
        "notes": payload.notes,
    }
    with FEEDBACK_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"status": "received", "message": "Feedback captured for future training loop", "data": record}


@app.get("/metrics/summary")
def metrics_summary():
    return build_summary()


@app.post("/metrics/reset")
def metrics_reset():
    reset_metrics()
    return {"status": "reset"}


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    return DASHBOARD_HTML
