# 🏗️ TCF Travel AI - System Architecture

## Overview

TCF Travel AI is a hybrid AI-powered travel management system with local extraction and cloud orchestration.

## Core Components

### 1. Local Agent (Windows PC)
**Purpose**: Extract flight data from multiple sources

```
Outlook Emails (win32com)
        ↓
   Email Parsing
        ↓
PDF Download (PyPDF2)
        ↓
Flight Data Extraction (Claude API)
        ↓
REST API Sync to Backend
```

**Tech Stack**:
- Python 3.11+
- PyWin32 (Outlook automation)
- PyPDF2 (PDF extraction)
- Anthropic Claude (AI parsing)
- AsyncIO (concurrent processing)
- Schedule (periodic sync)

**Features**:
- ✅ Outlook folder monitoring
- ✅ PDF e-ticket parsing
- ✅ AI-powered data extraction
- ✅ Manual flight entry
- ✅ 15-minute sync intervals
- ✅ Duplicate detection

### 2. FastAPI Backend (Cloud/Local)
**Purpose**: Central orchestration hub

```
Flight API Endpoints
        ↓
    Database Layer
        ↓
   AI Agents (LangGraph)
        ↓
Notification Service
```

**Tech Stack**:
- FastAPI (async HTTP server)
- Python 3.11+
- Pydantic (data validation)
- Anthropic Claude (LangGraph agents)
- PostgreSQL (production DB)
- Redis (caching)

**Responsibilities**:
- ✅ RESTful API for flights/expenses
- ✅ Flight status tracking (AviationStack)
- ✅ Expense optimization (AI agent)
- ✅ Multi-channel notifications
- ✅ Real-time status updates
- ✅ Historical data storage

**API Structure**:
```
/flights
  ├── GET (list all)
  ├── POST /add (add flight)
  ├── GET /{id} (get details)
  ├── POST /{id}/status (update)
  └── GET /{id}/track (AI tracking)

/expenses
  ├── POST /add (record expense)
  ├── GET /flight/{id} (get expenses)
  └── POST /{id}/optimize (AI optimization)

/notifications
  └── GET (log history)
```

### 3. React Dashboard (Frontend)
**Purpose**: Interactive user interface

```
User Actions (Forms)
        ↓
API Calls (Fetch)
        ↓
Real-time Display
        ↓
Notifications
```

**Tech Stack**:
- React 18+
- CSS Grid/Flexbox
- Fetch API (HTTP client)
- Responsive design

**Screens**:
- ✈️ Flights (add, track, list)
- 💸 Expenses (record, analyze)
- 🔔 Alerts (notification history)
- 📊 Analytics (future)

### 4. AI Agents (Claude + LangGraph)
**Purpose**: Intelligent decision making

#### Flight Status Tracker Agent
```
Flight ID
   ↓
Get Current Status (AviationStack API)
   ↓
Compare with Stored Status
   ↓
Analyze Changes
   ↓
Determine Alert Severity
   ↓
Suggest Notification Channels
   ↓
Generate Message
   ↓
Return to Backend
```

**Inputs**:
- Flight ID
- Current flight details
- AviationStack status data

**Outputs**:
```json
{
  "alert_needed": true,
  "severity": "high",
  "channels": ["email", "whatsapp", "teams"],
  "message": "Flight delayed by 45 minutes",
  "gate": "B12"
}
```

#### Expense Optimizer Agent
```
Flight ID
   ↓
Fetch All Expenses
   ↓
Analyze by Category
   ↓
Compare Historical Data
   ↓
Identify Overspending
   ↓
Generate Recommendations
   ↓
Return Analysis
```

**Inputs**:
- Flight details
- Expense breakdown
- TCF historical averages

**Outputs**:
```json
{
  "total_cost": {
    "pkr": 85000,
    "usd": 306
  },
  "breakdown": {
    "flight": 25000,
    "hotel": 45000,
    "transport": 10000,
    "meals": 5000
  },
  "optimization": [
    "Hotel cost 20% above TCF average",
    "Consider switching airline for return flight",
    "Budget $20 for meals daily"
  ]
}
```

## Data Flow Diagrams

### Flight Ingestion Pipeline
```
┌─────────────────┐
│  Outlook Email  │
└────────┬────────┘
         │
         ↓
┌─────────────────────────┐
│ Local Agent Runner      │
│ • Extract email body    │
│ • Download PDF          │
│ • Parse with Claude AI  │
└────────┬────────────────┘
         │
         ↓
┌──────────────────────┐
│ REST POST /flights   │
│ (flight JSON)        │
└────────┬─────────────┘
         │
         ↓
┌──────────────────────┐
│ FastAPI Backend      │
│ • Validate          │
│ • Store in DB       │
│ • Index for search  │
└─────────────────────┘
```

### Flight Status Update Pipeline
```
┌──────────────────────┐
│ Scheduled Task       │
│ (Every 15 minutes)   │
└────────┬─────────────┘
         │
         ↓
┌──────────────────────┐
│ Query Active Flights │
│ (Not landed/cancelled)
└────────┬─────────────┘
         │
         ↓
┌──────────────────────┐
│ AviationStack API    │
│ (flight_number+date) │
└────────┬─────────────┘
         │
         ↓
┌──────────────────────────┐
│ Claude Flight Agent      │
│ • Analyze status         │
│ • Determine alert level  │
│ • Suggest channels       │
└────────┬─────────────────┘
         │
         ↓
┌──────────────────────────┐
│ Send Notifications       │
│ • Email (SMTP)          │
│ • WhatsApp (CallMeBot)  │
│ • Teams (Webhook)       │
└──────────────────────────┘
```

## Database Schema (Production)

### Flights Table
```sql
CREATE TABLE flights (
    id SERIAL PRIMARY KEY,
    flight_id VARCHAR(255) UNIQUE,
    booking_ref VARCHAR(50),
    airline VARCHAR(3),
    flight_number VARCHAR(10),
    origin VARCHAR(3),           -- IATA code
    destination VARCHAR(3),      -- IATA code
    departure TIMESTAMP,
    arrival TIMESTAMP,
    passenger_name VARCHAR(100),
    status VARCHAR(20),          -- scheduled, boarding, departed, etc.
    cost_pkr NUMERIC(12,2),
    cost_usd NUMERIC(12,2),
    gate VARCHAR(10),
    delay_minutes INTEGER,
    source VARCHAR(20),          -- outlook, pdf, manual, api
    extracted_at TIMESTAMP,
    updated_at TIMESTAMP,
    created_at TIMESTAMP
);

CREATE TABLE expenses (
    id SERIAL PRIMARY KEY,
    expense_id VARCHAR(255) UNIQUE,
    flight_id VARCHAR(255) REFERENCES flights(flight_id),
    category VARCHAR(50),        -- flight, hotel, transport, meals, misc
    amount_pkr NUMERIC(12,2),
    amount_usd NUMERIC(12,2),
    date TIMESTAMP,
    description TEXT,
    receipt_url VARCHAR(500),
    created_at TIMESTAMP
);

CREATE TABLE notifications (
    id SERIAL PRIMARY KEY,
    flight_id VARCHAR(255) REFERENCES flights(flight_id),
    channel VARCHAR(20),         -- email, whatsapp, teams
    status VARCHAR(20),          -- sent, failed, pending
    message TEXT,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMP
);
```

## Deployment Architecture

### Local Development
```
Windows PC
├── Backend (port 8000)
│   └── FastAPI
├── Frontend (port 3000)
│   └── React Dev Server
├── Local Agent (interactive)
│   └── Flight Extractor
└── SQLite (simple storage)
```

### Production (Docker Compose)
```
Cloud Server (Ubuntu)
├── Nginx (port 80, 443)
├── Backend (port 8000, internal)
│   └── FastAPI + Uvicorn
├── Frontend (port 3000, internal)
│   └── React + Nginx
├── PostgreSQL (port 5432, internal)
│   └── Database
├── Redis (port 6379, internal)
│   └── Cache
└── Local Agent (separate cron)
    └── Scheduled sync
```

## Scalability Considerations

### Horizontal Scaling
```
Load Balancer
├── Backend Instance 1 (port 8000)
├── Backend Instance 2 (port 8000)
└── Backend Instance 3 (port 8000)
     ↓
     PostgreSQL (shared)
     Redis (shared)
```

### Performance Optimizations
1. **Database Indexing**
   - `CREATE INDEX idx_flight_id ON flights(flight_id)`
   - `CREATE INDEX idx_booking_date ON flights(departure)`

2. **Caching Strategy**
   - Cache flight status (Redis, 5 min TTL)
   - Cache optimization recommendations (Redis, 1 hour TTL)
   - Cache notification log (in-memory, last 100)

3. **Async Processing**
   - Non-blocking notifications (Celery queue)
   - Background flight status updates
   - Async API calls (httpx)

4. **Database Connection Pooling**
   - SQLAlchemy connection pool
   - Redis connection pool
   - HTTP connection reuse

## Security Architecture

### Data Protection
- Environment variables for secrets
- HTTPS/SSL for all communications
- JWT authentication (future)
- SQL parameterized queries
- Input validation (Pydantic)

### Network Security
- Firewall rules (only 80, 443)
- CORS validation
- Rate limiting (nginx)
- DDoS protection (Cloudflare optional)

### API Security
- Request logging
- Error sanitization (no stack traces to client)
- Request size limits
- Timeout management
- SQL injection prevention

## Monitoring & Logging

### Logs
- Application logs → /var/log/app/
- Nginx access → /var/log/nginx/access.log
- Database queries → PostgreSQL logs
- Docker container logs → `docker-compose logs`

### Metrics
- Request count/latency (Prometheus)
- Database connection pool usage
- Memory/CPU usage
- Disk I/O

### Alerts
- Failed flight sync
- Database connection errors
- Notification delivery failures
- High API error rates
- Resource exhaustion

## Disaster Recovery

### Backup Strategy
- Daily PostgreSQL dumps
- 30-day retention
- Encrypted backups
- Off-site storage (AWS S3)

### Recovery Procedure
```
1. Restore database from latest backup
2. Replay API requests from logs
3. Re-sync flights from source emails/PDFs
4. Verify notification integrity
```

### High Availability
- Database replication (standby)
- Redis persistence
- Multi-zone deployment
- Load balancer failover
- Auto-scaling on CPU > 70%

---

**System Designed for**: Production use at TCF with 100+ daily flights, multi-team access, real-time notifications, and AI-powered insights.
