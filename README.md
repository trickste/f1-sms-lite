# F1-SMS-Lite

A small **cost-aware transaction extraction and categorisation pipeline** built from noisy SMS-style financial text.

## Architecture

```text
Raw SMS
  ↓
Cleaner / PII masking
  ↓
Message type detector
  ↓
Transaction field extractor
  ↓
Rule-based categorisation for obvious cases
  ↓
ML categorisation for ambiguous cases
  ↓
Confidence threshold
  ↓
Fallback / review path
  ↓
FastAPI response
  ↓
Metrics: latency, source, confidence, estimated cost unit
```

## Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python3.12 -m pip install -r requirements.txt
```

Windows PowerShell:

```powershell
python3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python3.12 -m pip install -r requirements.txt
```

## Step 1: Create weak labels

```bash
python3.12 training/weak_label.py --input data/raw_sms.csv --output data/labelled_sms.csv
```

This generates:

- `clean_text`
- `message_type`
- extracted fields
- weak category labels

## Step 2: Train the baseline model

```bash
python3.12 training/train.py --input data/labelled_sms.csv
```

This trains:

- TF-IDF vectorizer
- Logistic Regression classifier
- Label encoder

and saves them in `models/`.

## Step 3: Evaluate

```bash
python3.12 training/train_variants.py --input data/labelled_sms.csv --activate-recommended
```

It prints:

- accuracy
- macro F1
- weighted F1
- Avg latency ms
- Artifact size MB
- Run ID
- Model paths
- Classification Report (precision, recall, f1-score, support)

## Step 4: Run FastAPI

```bash
uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000/docs
```

## Example requests

### Health

```bash
curl http://localhost:8000/health
```

### Categorise one SMS

```bash
curl -X POST http://localhost:8000/sms/categorize \
  -H "Content-Type: application/json" \
  -d '{"sender":"JK-SmplPL","text":"Rs.95.15 on Zomato charged via Simpl."}'
```

Example response:

```json
{
  "is_transaction": true,
  "message_type": "transaction",
  "amount": 95.15,
  "direction": "debit",
  "merchant": "Zomato",
  "payment_mode": "BNPL",
  "bank": null,
  "category": "Food & Drinks",
  "confidence": 0.97,
  "source": "rule",
  "estimated_cost_units": 0.1,
  "model_version": "f1-sms-lite-v1",
  "latency_ms": 1.23
}
```

### OTP filtering

```bash
curl -X POST http://localhost:8000/sms/categorize \
  -H "Content-Type: application/json" \
  -d '{"sender":"JM-ZOMATO","text":"704982 is your Zomato verification code. Enjoy :-)"}'
```

### Batch categorisation

```bash
curl -X POST http://localhost:8000/sms/categorize/batch \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"sender":"JK-SmplPL","text":"Rs.95.15 on Zomato charged via Simpl."},
      {"sender":"JM-ZOMATO","text":"704982 is your Zomato verification code."}
    ]
  }'
```

### Feedback

```bash
curl -X POST http://localhost:8000/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Rs.500 paid to unknownmerchant@upi",
    "predicted_category": "Transfer",
    "corrected_category": "Food & Drinks",
    "notes": "User manually corrected the category"
  }'
```

## Cost-aware routing

This project intentionally does not call ML for everything.

| Path | Use case | Cost unit |
|---|---|---:|
| `rule_filter` | OTP / promotion / security alert | 0.05 |
| `rule` | obvious merchant/category | 0.10 |
| `model` | ambiguous financial text | 1.00 |
| `fallback` | low confidence / unknown case | 1.50 |

Key idea:

> The cheapest inference is the one we avoid.


## Observability

This project includes a tiny in-memory observability layer to demonstrate production thinking.

```bash
http://localhost:8000/metrics/summary
http://localhost:8000/dashboard
```

The dashboard shows:

- total requests
- estimated cost units
- average latency
- avoided model call rate
- Model/Fallback Calls
- category distribution
- low-confidence rate

This is intentionally simple. In production, I would send these metrics to CloudWatch/X-Ray/Grafana/Prometheus.

See `docs/architecture.md` for the architecture diagram.

---

## MLOps(Sample): model registry and model comparison

This version includes a lightweight model registry so every training run is stored separately.

Each run stores:

- model artifacts
- training/evaluation metrics
- classification report
- confusion matrix
- model size
- inference latency benchmark
- estimated cost per 1,000 predictions
- model/vectorizer parameters

Train one model and activate it:

```bash
python training/train.py --input data/labelled_sms.csv --run-name baseline_lr
```

Train multiple model variants without activating each one:

```bash
python training/train_variants.py --input data/labelled_sms.csv --activate-recommended
```

Compare models through API:

```bash
curl http://localhost:8000/model/compare
```

Open the dashboard:

```text
http://localhost:8000/dashboard
```

The dashboard compares models using quality and production signals together:

- Accuracy
- Macro F1
- Weighted F1
- Average inference latency
- Model artifact size
- Estimated cost per 1,000 predictions
- Recommendation score

