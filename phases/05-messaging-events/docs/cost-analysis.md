# Cost Analysis — Phase 05 (Messaging and Event Processing)

| Deployment Mode | Footprint | Estimated Cost | Notes |
| :--- | :--- | :--- | :--- |
| Local Python (`uvicorn`) | Minimal in-process queue & ledger | \$0 | Fast iteration inside 8 GB Mac constraint |
| Docker / Colima | `256m` RAM / `0.5` CPU cap | \$0 | Non-root container verified |
| LocalStack (`sqs,logs,iam`) | `1024m` RAM cap | \$0 | No unnecessary SNS/EventBridge runtime overhead (`ADR-001`) |
| AWS SQS Standard + DLQ | First 1M requests/month free; ~\$0.40 per additional 1M requests | Near zero at moderate volume | ~2–3 API calls per event (Send, Receive, Delete); avoids SNS/EventBridge hop charges unless fan-out is required |
