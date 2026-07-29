from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime, timedelta
import httpx
import asyncio
import json
from typing import Optional, List
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="TCF Travel AI System", version="1.0.0")

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ Models ============
class Flight(BaseModel):
    booking_ref: str
    airline: str
    flight_number: str
    origin: str
    destination: str
    departure: datetime
    arrival: datetime
    passenger_name: str
    status: str = "scheduled"
    cost_pkr: float
    cost_usd: float
    notes: Optional[str] = None

class Expense(BaseModel):
    expense_id: str
    flight_id: str
    category: str  # flight, hotel, transport, meals, misc
    amount_pkr: float
    amount_usd: float
    date: datetime
    description: str
    receipt_url: Optional[str] = None

class NotificationLog(BaseModel):
    flight_id: str
    channel: str  # email, whatsapp, teams
    status: str  # success, failed, pending
    message: str
    timestamp: datetime

class FlightStatusUpdate(BaseModel):
    flight_id: str
    new_status: str
    gate: Optional[str] = None
    delay_minutes: int = 0

# ============ In-Memory Storage (Replace with DB in production) ============
flights_db = {}
expenses_db = {}
notifications_log = []

# ============ External API Keys ============
AVIATIONSTACK_API_KEY = os.getenv("AVIATIONSTACK_API_KEY", "")
WHATSAPP_API_KEY = os.getenv("WHATSAPP_API_KEY", "")  # CallMeBot
TEAMS_WEBHOOK_URL = os.getenv("TEAMS_WEBHOOK_URL", "")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# ============ Flight Status Lookup ============
async def get_flight_status_aviationstack(flight_number: str, date: str) -> dict:
    """
    Fetch real-time flight status from AviationStack API
    date format: YYYY-MM-DD
    """
    url = "http://api.aviationstack.com/v1/flights"
    params = {
        "access_key": AVIATIONSTACK_API_KEY,
        "flight_iata": flight_number,
        "flight_date": date
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, timeout=10)
            data = response.json()
            
            if data.get("data"):
                flight_data = data["data"][0]
                return {
                    "status": flight_data["flight_status"],
                    "departure_gate": flight_data.get("departure", {}).get("gate"),
                    "departure_delay": flight_data.get("departure", {}).get("delay"),
                    "arrival_gate": flight_data.get("arrival", {}).get("gate"),
                    "arrival_delay": flight_data.get("arrival", {}).get("delay"),
                    "aircraft": flight_data.get("aircraft", {}).get("iata")
                }
            return {"status": "unknown", "error": "Flight not found"}
    except Exception as e:
        return {"status": "error", "error": str(e)}

# ============ Notification Functions ============
async def send_email(to_email: str, subject: str, body: str) -> bool:
    """Send email notification"""
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        msg = MIMEMultipart()
        msg["From"] = SMTP_USER
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "html"))
        
        with smtplib.SMTP(SMTP_SERVER, 587) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"Email failed: {e}")
        return False

async def send_whatsapp(phone: str, message: str) -> bool:
    """Send WhatsApp via CallMeBot"""
    try:
        url = f"https://api.callmebot.com/whatsapp.php"
        params = {
            "phone": phone,
            "text": message,
            "apikey": WHATSAPP_API_KEY
        }
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, timeout=10)
            return response.status_code == 200
    except Exception as e:
        print(f"WhatsApp failed: {e}")
        return False

async def send_teams(message: str, flight_data: dict) -> bool:
    """Send notification to Microsoft Teams"""
    try:
        payload = {
            "@type": "MessageCard",
            "@context": "https://schema.org/extensions",
            "summary": f"Flight Update: {flight_data.get('flight_number')}",
            "themeColor": "0078D4",
            "sections": [{
                "activityTitle": f"✈️ {flight_data.get('airline')} {flight_data.get('flight_number')}",
                "activitySubtitle": f"{flight_data.get('origin')} → {flight_data.get('destination')}",
                "facts": [
                    {"name": "Status", "value": flight_data.get('status', 'N/A')},
                    {"name": "Departure", "value": str(flight_data.get('departure', 'N/A'))},
                    {"name": "Gate", "value": flight_data.get('gate', 'TBD')},
                    {"name": "Message", "value": message}
                ]
            }]
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(TEAMS_WEBHOOK_URL, json=payload, timeout=10)
            return response.status_code == 200
    except Exception as e:
        print(f"Teams failed: {e}")
        return False

# ============ AI Agent Integration (LangGraph) ============
async def call_claude_agent(prompt: str, system_prompt: str = "") -> str:
    """Call Claude API for agent reasoning"""
    try:
        import anthropic
        
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model="claude-opus-4-1",
            max_tokens=1024,
            system=system_prompt,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text
    except Exception as e:
        print(f"Claude API error: {e}")
        return ""

# ============ Expense Optimization Agent ============
async def optimize_expenses(flight_id: str) -> dict:
    """AI agent to analyze and optimize travel expenses"""
    
    flight = flights_db.get(flight_id)
    expenses = [e for e in expenses_db.values() if e["flight_id"] == flight_id]
    
    expenses_json = json.dumps(expenses, default=str)
    
    prompt = f"""
    Analyze these travel expenses and provide optimization recommendations:
    
    Flight: {flight}
    Expenses: {expenses_json}
    
    Provide:
    1. Total cost breakdown (PKR vs USD)
    2. Areas of overspending
    3. Budget optimization suggestions
    4. Cost comparison with typical TCF travel expenses
    
    Format as JSON.
    """
    
    response = await call_claude_agent(
        prompt,
        system_prompt="You are a travel expense optimization expert. Analyze expenses and provide actionable cost-saving recommendations."
    )
    
    try:
        return json.loads(response)
    except:
        return {"analysis": response}

# ============ Flight Status Tracker Agent ============
async def track_flight_status(flight_id: str) -> dict:
    """AI agent to track flight status and alert on changes"""
    
    flight = flights_db.get(flight_id)
    if not flight:
        return {"error": "Flight not found"}
    
    # Get real-time status
    flight_date = flight["departure"].strftime("%Y-%m-%d")
    status_data = await get_flight_status_aviationstack(flight["flight_number"], flight_date)
    
    # Determine if alert needed
    prompt = f"""
    Flight Status Update:
    Flight: {flight['airline']} {flight['flight_number']}
    Route: {flight['origin']} → {flight['destination']}
    Previous Status: {flight['status']}
    New Status: {status_data.get('status')}
    Delay: {status_data.get('departure_delay', 0)} minutes
    
    Determine:
    1. Alert needed? (yes/no)
    2. Alert severity (low/medium/high)
    3. Recommended notification channels
    4. Message to send
    
    Format as JSON.
    """
    
    response = await call_claude_agent(
        prompt,
        system_prompt="You are a flight monitoring expert. Determine if passenger alerts are needed based on flight status changes."
    )
    
    try:
        return json.loads(response)
    except:
        return {"status_data": status_data, "analysis": response}

# ============ API Endpoints ============

@app.get("/")
async def root():
    return {"message": "TCF Travel AI System Online", "version": "1.0.0"}

@app.post("/flights/add")
async def add_flight(flight: Flight):
    """Add new flight to tracking"""
    flight_id = f"{flight.booking_ref}_{datetime.now().timestamp()}"
    flights_db[flight_id] = flight.dict()
    flights_db[flight_id]["flight_id"] = flight_id
    flights_db[flight_id]["created_at"] = datetime.now().isoformat()
    return {"flight_id": flight_id, "message": "Flight added successfully"}

@app.get("/flights/{flight_id}")
async def get_flight(flight_id: str):
    """Get flight details"""
    if flight_id not in flights_db:
        raise HTTPException(status_code=404, detail="Flight not found")
    return flights_db[flight_id]

@app.get("/flights")
async def list_flights():
    """List all tracked flights"""
    return {"flights": list(flights_db.values()), "total": len(flights_db)}

@app.post("/flights/{flight_id}/status")
async def update_flight_status(flight_id: str, update: FlightStatusUpdate, background_tasks: BackgroundTasks):
    """Update flight status and trigger notifications"""
    if flight_id not in flights_db:
        raise HTTPException(status_code=404, detail="Flight not found")
    
    flight = flights_db[flight_id]
    old_status = flight.get("status")
    
    flight["status"] = update.new_status
    if update.gate:
        flight["gate"] = update.gate
    flight["delay_minutes"] = update.delay_minutes
    
    # Trigger notifications in background
    background_tasks.add_task(
        notify_status_change,
        flight_id,
        old_status,
        update.new_status,
        update.delay_minutes
    )
    
    return {"message": "Flight status updated", "flight_id": flight_id}

@app.post("/expenses/add")
async def add_expense(expense: Expense):
    """Add travel expense"""
    expense_id = f"EXP_{datetime.now().timestamp()}"
    expenses_db[expense_id] = expense.dict()
    return {"expense_id": expense_id, "message": "Expense recorded"}

@app.get("/expenses/flight/{flight_id}")
async def get_flight_expenses(flight_id: str):
    """Get expenses for a flight"""
    expenses = [e for e in expenses_db.values() if e["flight_id"] == flight_id]
    total_pkr = sum(e["amount_pkr"] for e in expenses)
    total_usd = sum(e["amount_usd"] for e in expenses)
    return {
        "expenses": expenses,
        "total_pkr": total_pkr,
        "total_usd": total_usd
    }

@app.post("/expenses/{flight_id}/optimize")
async def optimize_flight_expenses(flight_id: str):
    """Run expense optimization agent"""
    optimization = await optimize_expenses(flight_id)
    return optimization

@app.get("/flights/{flight_id}/track")
async def check_flight_status(flight_id: str):
    """Track flight status with AI agent"""
    tracking = await track_flight_status(flight_id)
    return tracking

@app.get("/notifications")
async def get_notifications(limit: int = 50):
    """Get notification log"""
    return {"notifications": notifications_log[-limit:], "total": len(notifications_log)}

# ============ Background Tasks ============

async def notify_status_change(flight_id: str, old_status: str, new_status: str, delay_minutes: int):
    """Send notifications when flight status changes"""
    flight = flights_db.get(flight_id)
    if not flight:
        return
    
    # Determine notification message
    if new_status == "delayed":
        message = f"✈️ {flight['airline']} {flight['flight_number']} is delayed by {delay_minutes} minutes"
    elif new_status == "boarding":
        message = f"✈️ {flight['airline']} {flight['flight_number']} is now boarding"
    elif new_status == "departed":
        message = f"✈️ {flight['airline']} {flight['flight_number']} has departed"
    else:
        message = f"✈️ Flight status update: {new_status}"
    
    # Send multi-channel notifications
    channels = ["email", "whatsapp", "teams"]
    for channel in channels:
        try:
            if channel == "email":
                await send_email(
                    "travel@tcf.org.pk",
                    f"Flight Update: {flight['flight_number']}",
                    f"<h3>{message}</h3><p>Details: {flight['passenger_name']} - {flight['booking_ref']}</p>"
                )
            elif channel == "whatsapp":
                await send_whatsapp("+923001234567", message)  # Replace with actual number
            elif channel == "teams":
                await send_teams(message, flight)
            
            notifications_log.append({
                "flight_id": flight_id,
                "channel": channel,
                "status": "sent",
                "message": message,
                "timestamp": datetime.now().isoformat()
            })
        except Exception as e:
            notifications_log.append({
                "flight_id": flight_id,
                "channel": channel,
                "status": "failed",
                "message": str(e),
                "timestamp": datetime.now().isoformat()
            })

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
