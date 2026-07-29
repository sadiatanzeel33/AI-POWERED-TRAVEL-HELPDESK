# ⚡ TCF Travel AI System - Quick Start (5 Minutes)

## 🚀 Get Running in 5 Minutes

### Option 1: Windows Local (Recommended for First-Time)

```bash
# Step 1: Run setup (1 minute)
setup.bat

# Step 2: Configure API keys (1 minute)
# .env file opens automatically
# Fill in ANTHROPIC_API_KEY and others

# Step 3: Start 3 terminals (2 minutes)

# Terminal 1
python backend/main.py
# Opens http://localhost:8000

# Terminal 2
python agents/local_agent.py
# Choose option 1 to scan Outlook

# Terminal 3
cd frontend && npm start
# Opens http://localhost:3000

# Step 4: Test (1 minute)
# Go to http://localhost:3000
# Add a flight manually
# Click "Track Status"
```

### Option 2: Cloud Docker (5-10 minutes)

```bash
# Step 1: Setup (2 min)
cp .env.example .env
nano .env  # Add your API keys

# Step 2: Deploy (3 min)
docker-compose up -d

# Step 3: Access
# Frontend: http://localhost (or your domain)
# API: http://localhost:8000/docs
# Check: docker-compose ps
```

---

## 🔑 Required API Keys (Get These First)

### 1. Anthropic (Claude API)
- Go to: https://console.anthropic.com/account/keys
- Create API key
- Copy to `.env` → `ANTHROPIC_API_KEY`

### 2. AviationStack (Flight Status)
- Go to: https://aviationstack.com
- Sign up (free tier)
- Copy API key to `.env` → `AVIATIONSTACK_API_KEY`

### 3. WhatsApp (CallMeBot)
- Go to: https://www.callmebot.com/blog/free-api-whatsapp-messages/
- Follow instructions
- Copy API key to `.env` → `WHATSAPP_API_KEY`

### 4. Microsoft Teams (Webhook)
- Open Microsoft Teams
- Click channel → Connectors → Webhook
- Copy URL to `.env` → `TEAMS_WEBHOOK_URL`

### 5. Email (Gmail)
- Go to: https://myaccount.google.com/apppasswords
- Generate app password
- Copy to `.env` → `SMTP_USER` & `SMTP_PASSWORD`

---

## 📝 First Flight Entry

### Option A: Manual (Dashboard)
1. Go to http://localhost:3000
2. Click **Flights** tab
3. Fill form:
   - Booking Ref: `PK123`
   - Airline: `PK`
   - Flight #: `201`
   - From: `KHI`
   - To: `ISB`
   - Passenger: `John Doe`
   - Departure: `2024-01-15 10:00`
   - Arrival: `2024-01-15 12:00`
   - Cost: `25000 PKR`
4. Click **Add Flight**

### Option B: Auto (Outlook)
1. Save flight PDF in `~/Downloads/FlightTickets/`
2. Local Agent extracts automatically every 15 min
3. Or manually: Run agent → Select option 1

---

## 🎮 Dashboard Quick Tour

### Flights Tab
- **View all flights** with status
- **Track status** → Real-time AI updates
- **Optimize cost** → AI recommendations
- **Add expense** → Record costs

### Expenses Tab
- **Record expenses** (flight, hotel, meals, etc.)
- **Category breakdown** with totals
- **Currency support** (PKR + USD)

### Alerts Tab
- **Notification history** (email, WhatsApp, Teams)
- **Success/failure logs**
- **Timestamps** for audit trail

---

## 🔍 Test Endpoints (Using curl)

```bash
# Add flight
curl -X POST http://localhost:8000/flights/add \
  -H "Content-Type: application/json" \
  -d '{
    "booking_ref": "TEST123",
    "airline": "PK",
    "flight_number": "201",
    "origin": "KHI",
    "destination": "ISB",
    "departure": "2024-01-15T10:00:00Z",
    "arrival": "2024-01-15T12:00:00Z",
    "passenger_name": "Test User",
    "cost_pkr": 25000,
    "cost_usd": 90
  }'

# List flights
curl http://localhost:8000/flights

# View API docs (interactive)
# Visit: http://localhost:8000/docs
```

---

## 🛠️ Common Tasks

### Check if Backend is Running
```bash
curl http://localhost:8000
# Should return: {"message": "TCF Travel AI System Online"}
```

### View Live Logs
```bash
# Windows
# Keep terminal window open while running

# Docker
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Stop Services
```bash
# Windows: Press Ctrl+C in each terminal

# Docker
docker-compose down
```

### Restart Everything
```bash
# Windows
# Close all terminals and run setup.bat again

# Docker
docker-compose restart
```

---

## ❌ Quick Troubleshooting

| Issue | Solution |
|-------|----------|
| "Port 8000 in use" | `taskkill /F /IM python.exe` (Windows) |
| "API key error" | Check .env file, ensure no spaces |
| "Outlook not found" | Verify folder name in .env matches exactly |
| "Connection refused" | Make sure backend is running on port 8000 |
| "npm not found" | Install Node.js from nodejs.org |
| "Docker error" | Run as Administrator, restart Docker Desktop |

---

## 📚 Full Documentation

- **README.md** - Complete feature guide
- **DEPLOYMENT.md** - Production setup
- **API Docs** - http://localhost:8000/docs (Swagger)

---

## 🎯 Next Steps

1. ✅ Run setup & configure API keys
2. ✅ Add first flight manually
3. ✅ Test flight tracking (click "Track Status")
4. ✅ Add expense for the flight
5. ✅ Check notifications log
6. ✅ Explore AI recommendations
7. ✅ Setup Outlook folder for auto-extraction
8. ✅ Deploy to cloud when ready

---

**You're ready! 🚀 Start with `setup.bat` or `docker-compose up -d`**
