# F1-SMS-Lite Architecture


```mermaid
flowchart TD
    A[Raw SMS] --> B[Cleaner + PII Masking]
    B --> C[Message Type Detector]
    C -->|OTP / Promo / Security| D[Rule Filter: No Model Call]
    C -->|Transaction| E[Transaction Extractor]
    E --> F[Merchant / Category Rules]
    F -->|Known Pattern| G[Rule Category Path]
    F -->|Unknown Pattern| H[TF-IDF + Logistic Regression]
    H --> I{Confidence >= 0.60?}
    I -->|Yes| J[Model Category Path]
    I -->|No| K[Fallback / Review Path]
    D --> L[FastAPI Response]
    G --> L
    J --> L
    K --> L
    L --> M[Metrics: latency, source, confidence, cost units]
    M --> N["/metrics/summary + /dashboard"]
```

## What this demonstrates

- Noisy text cleaning and basic PII masking
- Transaction vs non-transaction filtering
- Amount, direction, merchant, payment mode, and bank extraction
- Weak labelling for bootstrapping a dataset
- Lightweight classification baseline
- Rule/model/fallback routing
- In-memory observability for demo purposes
- Cost-aware inference thinking

## Production extensions

- Replace in-memory metrics with CloudWatch, X-Ray, Prometheus, or Grafana
- Replace weak labels with reviewed labels and user correction data
- Store feedback in Postgres/S3 instead of JSONL
- Add Redis for merchant/category cache
- Add SQS workers for async batch categorisation
- Add MLflow/SageMaker Model Registry for lifecycle and promotion
- Benchmark joblib vs ONNX Runtime for latency and memory
