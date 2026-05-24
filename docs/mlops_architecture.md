# F1-SMS-Lite MLOps Additions

This demo now has two layers:

## 1. Runtime categorisation layer

```text
SMS request
  -> Cleaner / PII masking
  -> Message detector
  -> Transaction extractor
  -> Rule path OR model path OR fallback path
  -> FastAPI response
  -> Runtime metrics
```

Tracked runtime signals:

- source: rule_filter, rule, model, fallback
- estimated cost units
- latency
- confidence
- category distribution
- low-confidence rate
- avoided model call rate

## 2. Model lifecycle layer

```text
labelled_sms.csv
  -> training/train.py
  -> model artifacts per run
  -> metrics.json
  -> classification_report.json
  -> confusion_matrix.csv
  -> model registry
  -> active model selection
  -> dashboard comparison
```

Tracked model signals:

- accuracy
- macro F1
- weighted F1
- class distribution
- model type
- vectorizer config
- artifact size
- average inference latency
- estimated cost per 1,000 predictions
- recommendation score

## Why this matters

The goal is not only to pick the most accurate model. The goal is to compare model quality with production constraints:

- Is the F1 improvement worth the latency?
- Is the model size acceptable?
- Can the model serve cheaply on CPU?
- Is a simpler model good enough when combined with rules/cache?
- Which model should be active in production?
