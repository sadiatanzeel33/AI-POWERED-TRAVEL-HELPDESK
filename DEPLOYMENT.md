# 🚀 TCF Travel AI System - Deployment Guide

## Overview
This guide covers both local development and cloud production deployment.

## 📋 Prerequisites

### For Local Windows Deployment
- Windows 10/11 Pro or Enterprise
- Python 3.10 or higher
- Microsoft Outlook (installed and configured)
- 8GB+ RAM
- Administrator access

### For Cloud Deployment
- Docker & Docker Compose
- Ubuntu Server 20.04 LTS+ or similar
- 2 vCPU + 4GB RAM minimum
- Public IP address or domain
- SSL certificate (optional but recommended)

### API Requirements (Both)
1. **Anthropic API**: https://console.anthropic.com
   - Get API key
   - Set monthly budget limits

2. **AviationStack**: https://aviationstack.com
   - Free tier: 100 requests/month
   - Paid tier: Higher limits

3. **WhatsApp (CallMeBot)**: https://www.callmebot.com
   - Free WhatsApp integration
   - Get phone number + API key

4. **Microsoft Teams Webhook**: 
   - In Teams channel → Connectors → Webhook
   - Copy webhook URL

5. **Email (SMTP)**:
   - Gmail: Use "App Password" (not regular password)
   - Office 365: Use your credentials

---

## 🖥️ LOCAL DEPLOYMENT (Windows)

### Step 1: Download & Extract
```bash
# Option A: From Git
git clone <repo-url>
cd tcf-travel-ai-system

# Option B: From ZIP
# Extract tcf-travel-ai-system.zip
# Open Command Prompt and navigate to folder
cd C:\path\to\tcf-travel-ai-system
```

### Step 2: Run Setup Script
```bash
# Run as Administrator (right-click → Run as administrator)
setup.bat

# This will:
# ✅ Check Python installation
# ✅ Create virtual environment
# ✅ Install dependencies
# ✅ Setup Outlook integration
# ✅ Create .env file
```

### Step 3: Configure API Keys
```bash
# The .env file will open automatically in Notepad
# Fill in all required fields:

ANTHROPIC_API_KEY=sk-ant-your_key_here
AVIATIONSTACK_API_KEY=your_key_here
WHATSAPP_API_KEY=your_key_here
TEAMS_WEBHOOK_URL=https://outlook.webhook.office.com/...
SMTP_USER=your@gmail.com
SMTP_PASSWORD=your_app_password
WHATSAPP_PHONE=+923001234567
```

### Step 4: Start Services

**Open 3 separate Command Prompt windows:**

**Window 1 - Backend Server:**
```bash
cd C:\path\to\tcf-travel-ai-system
venv\Scripts\activate
python backend/main.py

# Expected output:
# Uvicorn running on http://0.0.0.0:8000
# Press CTRL+C to quit
```

**Window 2 - Local Agent (Flight Extractor):**
```bash
cd C:\path\to\tcf-travel-ai-system
venv\Scripts\activate
python agents/local_agent.py

# Expected output:
# 🚀 TCF Travel Agent initialized
# TCF TRAVEL AI - Local Agent Menu
# 1. Run sync cycle (Outlook + Local PDFs)
# 2. Manual flight entry
# ... etc
```

**Window 3 - Frontend:**
```bash
cd C:\path\to\tcf-travel-ai-system\frontend
npm install  # Only first time
npm start

# Expected output:
# Compiled successfully!
# Local: http://localhost:3000
# On Your Network: http://192.168.x.x:3000
```

### Step 5: Access Dashboard
Open browser and go to: **http://localhost:3000**

### Step 6: Test Flight Extraction

In **Local Agent** window, select option: `1 (Run sync cycle)`

The agent will:
1. Scan Outlook for flight emails
2. Extract PDFs from downloads folder
3. Parse flight details with AI
4. Sync to backend automatically

### Step 7: Add Test Flight (Manual)

In **Dashboard**:
1. Go to **✈️ Flights** tab
2. Fill in flight details:
   - Booking Ref: `PK123`
   - Airline: `PK`
   - Flight: `201`
   - Origin: `KHI`
   - Destination: `ISB`
   - etc.
3. Click **Add Flight**
4. Flight appears in list

---

## ☁️ CLOUD DEPLOYMENT (Docker)

### Prerequisites Check
```bash
# Verify Docker installation
docker --version
docker-compose --version

# Expected: Docker version 20.10+, Docker Compose 1.29+
```

### Step 1: Get System Ready
```bash
# SSH into your cloud server
ssh -i your_key.pem ubuntu@your.server.ip

# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add user to docker group
sudo usermod -aG docker $USER
newgrp docker

# Verify
docker ps
```

### Step 2: Clone & Configure
```bash
# Clone repository
git clone <repo-url>
cd tcf-travel-ai-system

# Copy .env template
cp .env.example .env

# Edit configuration
nano .env

# Update these fields:
ANTHROPIC_API_KEY=sk-ant-xxx
AVIATIONSTACK_API_KEY=xxx
WHATSAPP_API_KEY=xxx
TEAMS_WEBHOOK_URL=https://outlook.webhook.office.com/...
SMTP_USER=your@gmail.com
SMTP_PASSWORD=app_password
DATABASE_URL=postgresql://tcf_travel:secure_password@postgres:5432/tcf_travel_db
DB_USER=tcf_travel
DB_PASSWORD=secure_password_123
```

### Step 3: Build & Deploy
```bash
# Build images
docker-compose build

# Start services in background
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

**Expected output:**
```
NAME                    STATUS
tcf-travel-backend      Up (healthy)
tcf-travel-frontend     Up
tcf-travel-db          Up (healthy)
tcf-travel-cache       Up (healthy)
tcf-travel-proxy       Up
```

### Step 4: Initialize Database
```bash
# Create tables
docker-compose exec backend python -c "
from backend.main import app
from sqlalchemy import create_engine
engine = create_engine('postgresql://tcf_travel:password@postgres:5432/tcf_travel_db')
# Run migrations here
"

# Or manually:
docker-compose exec postgres psql -U tcf_travel -d tcf_travel_db << EOF
CREATE TABLE IF NOT EXISTS flights (
    id SERIAL PRIMARY KEY,
    flight_id VARCHAR UNIQUE,
    booking_ref VARCHAR,
    airline VARCHAR,
    flight_number VARCHAR,
    origin VARCHAR(5),
    destination VARCHAR(5),
    departure TIMESTAMP,
    arrival TIMESTAMP,
    passenger_name VARCHAR,
    status VARCHAR DEFAULT 'scheduled',
    cost_pkr NUMERIC,
    cost_usd NUMERIC,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS expenses (
    id SERIAL PRIMARY KEY,
    expense_id VARCHAR UNIQUE,
    flight_id VARCHAR REFERENCES flights(flight_id),
    category VARCHAR,
    amount_pkr NUMERIC,
    amount_usd NUMERIC,
    date TIMESTAMP,
    description TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
EOF
```

### Step 5: Configure SSL/HTTPS
```bash
# Option A: Let's Encrypt (Free)
sudo apt install certbot python3-certbot-nginx
sudo certbot certonly --standalone -d your.domain.com

# Copy certificates
sudo cp /etc/letsencrypt/live/your.domain.com/fullchain.pem ./ssl/cert.pem
sudo cp /etc/letsencrypt/live/your.domain.com/privkey.pem ./ssl/key.pem
sudo chown $USER:$USER ./ssl/*

# Option B: Self-signed (Testing only)
openssl req -x509 -newkey rsa:4096 -keyout ssl/key.pem -out ssl/cert.pem -days 365 -nodes

# Uncomment HTTPS section in nginx.conf
nano nginx.conf
# Uncomment lines after "HTTPS Server"

# Restart nginx
docker-compose restart nginx
```

### Step 6: Domain Setup
```bash
# Point domain to your server's IP
# In your DNS provider (GoDaddy, Route53, etc.):
# A record: your.domain.com → your.server.ip

# Test
nslookup your.domain.com
# Should show your server IP
```

### Step 7: Access
- **Dashboard**: https://your.domain.com
- **API**: https://your.domain.com/api/flights
- **API Docs**: https://your.domain.com/docs

### Step 8: Backup Strategy
```bash
# Daily backup of database
docker-compose exec postgres pg_dump -U tcf_travel tcf_travel_db > backup_$(date +%Y%m%d).sql

# Or automated:
crontab -e
# Add: 0 2 * * * cd /path/to/tcf-travel-ai && docker-compose exec -T postgres pg_dump -U tcf_travel tcf_travel_db > backups/backup_$(date +\%Y\%m\%d).sql
```

### Step 9: Monitoring
```bash
# View real-time logs
docker-compose logs -f backend

# Monitor container health
docker stats

# Check disk space
df -h

# Check memory usage
free -h
```

---

## 🔄 Production Checklist

- [ ] All API keys configured and tested
- [ ] Database backed up
- [ ] SSL certificates installed
- [ ] Domain pointing to server
- [ ] Firewall configured (allow 80, 443)
- [ ] Rate limiting enabled (nginx)
- [ ] Error logging setup (check docker logs)
- [ ] Monitoring alerts configured
- [ ] Auto-restart on crash configured
  ```bash
  # Enable auto-restart
  docker update --restart unless-stopped tcf-travel-backend
  docker update --restart unless-stopped tcf-travel-frontend
  docker update --restart unless-stopped tcf-travel-db
  ```

---

## 🆘 Troubleshooting

### Local Windows Issues

**Problem**: "Python not found"
```bash
# Solution: Add Python to PATH
# Go to System Properties → Environment Variables
# Add: C:\Python311 (or your version)
```

**Problem**: "Outlook not detected"
```bash
# Solution: Check folder name
# In agents/local_agent.py, verify:
OUTLOOK_FOLDER = "Travel Requests"  # Case-sensitive
```

**Problem**: "Port 8000 already in use"
```bash
# Solution: Find and kill process
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Cloud Deployment Issues

**Problem**: "Container exits immediately"
```bash
# Check logs
docker-compose logs backend

# Rebuild
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

**Problem**: "Cannot connect to database"
```bash
# Check postgres
docker-compose logs postgres

# Verify connection string in .env
# Format: postgresql://user:password@postgres:5432/dbname
```

**Problem**: "SSL certificate errors"
```bash
# Verify certificates exist
ls -la ssl/

# Renew if expired
sudo certbot renew

# Copy renewed certs
sudo cp /etc/letsencrypt/live/your.domain.com/* ./ssl/
```

---

## 📊 Performance Tuning

### Database
```sql
-- Add indexes for faster queries
CREATE INDEX idx_flight_id ON flights(flight_id);
CREATE INDEX idx_booking_ref ON flights(booking_ref);
CREATE INDEX idx_flight_date ON flights(departure);
```

### Cache
```bash
# Monitor Redis
docker-compose exec redis redis-cli INFO stats
```

### Nginx
```bash
# Increase worker connections in nginx.conf
# worker_connections 1024; → 2048
docker-compose up -d nginx
```

---

## 🔐 Security Hardening

### Firewall Rules
```bash
# Allow only necessary ports
sudo ufw enable
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw deny 8000/tcp   # Block backend direct access
```

### API Security
```bash
# Implement JWT authentication (future enhancement)
# Add API key authentication
# Use HTTPS only
```

### Database Security
```bash
# Change default password
# postgres: secure_password_123
docker-compose exec postgres psql -U tcf_travel
ALTER USER tcf_travel WITH PASSWORD 'new_strong_password';
```

---

## 📞 Support

For issues:
1. Check logs: `docker-compose logs`
2. Review this guide
3. Contact: tech-support@tcf.org.pk

---

**Happy Deploying! 🚀**
