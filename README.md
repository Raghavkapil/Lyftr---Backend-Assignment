# Lyftr---Backend-Assignment## 

### Run
make up

### Endpoints
- POST /webhook
- GET /messages
- GET /stats
- GET /health/live
- GET /health/ready
- GET /metrics

### Design
- HMAC SHA256 validation using raw body
- SQLite idempotency via primary key
- Offset pagination
- Simple SQL aggregation for stats

### Setup Used
VSCode + ChatGPT
