"""
TCF Travel AI - Local Agent Runner
Runs on Windows PC to extract flight data from multiple sources and sync with cloud backend
"""

import os
import json
import httpx
import asyncio
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
from dotenv import load_dotenv
import schedule
import time

# PDF extraction
try:
    import PyPDF2
except:
    print("Installing PyPDF2...")
    os.system("pip install PyPDF2")
    import PyPDF2

# Outlook integration
try:
    from win32com.client import Dispatch
except:
    print("Installing pywin32...")
    os.system("pip install pywin32")
    from win32com.client import Dispatch

# Claude API
import anthropic

load_dotenv()

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
OUTLOOK_FOLDER = os.getenv("OUTLOOK_FOLDER", "Travel Requests")
PDF_DOWNLOAD_PATH = os.path.expanduser("~/Downloads/FlightTickets")
SYNC_INTERVAL_MINUTES = int(os.getenv("SYNC_INTERVAL_MINUTES", "15"))

# Ensure download directory exists
os.makedirs(PDF_DOWNLOAD_PATH, exist_ok=True)

class LocalTravelAgent:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.processed_flights = set()
        print("🚀 TCF Travel Agent initialized")
    
    # ========== Outlook Integration ==========
    def get_outlook_emails(self) -> List[Dict]:
        """Extract flight booking emails from Outlook"""
        try:
            outlook = Dispatch("Outlook.Application").GetNamespace("MAPI")
            folder = outlook.GetDefaultFolder(6)  # 6 = Inbox
            
            # Try to get specific folder
            try:
                for subfolder in folder.Folders:
                    if OUTLOOK_FOLDER.lower() in subfolder.Name.lower():
                        folder = subfolder
                        break
            except:
                pass
            
            emails = []
            for item in folder.Items:
                if hasattr(item, 'Subject') and 'flight' in item.Subject.lower():
                    emails.append({
                        'subject': item.Subject,
                        'body': item.Body,
                        'sender': item.SenderName,
                        'received': item.ReceivedTime.isoformat(),
                        'attachments': [att.FileName for att in item.Attachments]
                    })
            
            print(f"✉️  Found {len(emails)} flight-related emails in Outlook")
            return emails
        except Exception as e:
            print(f"❌ Outlook error: {e}")
            return []
    
    def extract_pdf_data(self, pdf_path: str) -> str:
        """Extract text from PDF (e-ticket)"""
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = ""
                for page in reader.pages:
                    text += page.extract_text()
            return text
        except Exception as e:
            print(f"❌ PDF extraction error: {e}")
            return ""
    
    # ========== Multi-Source Flight Extraction ==========
    async def extract_flight_from_text(self, text: str, source: str = "email") -> Optional[Dict]:
        """Use Claude to extract flight info from unstructured text"""
        
        prompt = f"""
        Extract flight booking details from this {source} text:
        
        {text[:2000]}
        
        Return ONLY valid JSON (no markdown, no preamble):
        {{
            "booking_ref": "string",
            "airline": "string",
            "flight_number": "string",
            "origin": "IATA code",
            "destination": "IATA code",
            "departure": "ISO datetime",
            "arrival": "ISO datetime",
            "passenger_name": "string",
            "cost_pkr": number,
            "cost_usd": number,
            "notes": "string"
        }}
        
        Return null if no valid flight found.
        """
        
        try:
            message = self.client.messages.create(
                model="claude-opus-4-1",
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = message.content[0].text.strip()
            
            # Clean JSON if wrapped in markdown
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
                response_text = response_text.strip()
            
            if response_text.lower() == "null":
                return None
            
            flight_data = json.loads(response_text)
            return flight_data
        except Exception as e:
            print(f"❌ Flight extraction error: {e}")
            return None
    
    async def scan_outlook_flights(self) -> List[Dict]:
        """Scan Outlook for flight bookings"""
        emails = self.get_outlook_emails()
        flights = []
        
        for email in emails:
            # Create unique key
            email_key = f"{email['sender']}_{email['received']}"
            if email_key in self.processed_flights:
                continue
            
            print(f"📧 Processing: {email['subject']}")
            
            # Extract from email body
            flight = await self.extract_flight_from_text(email['body'], "email")
            if flight:
                flights.append(flight)
                self.processed_flights.add(email_key)
            
            # Extract from attachments (PDFs)
            for attachment_name in email['attachments']:
                if attachment_name.endswith('.pdf'):
                    pdf_path = os.path.join(PDF_DOWNLOAD_PATH, attachment_name)
                    if os.path.exists(pdf_path):
                        pdf_text = self.extract_pdf_data(pdf_path)
                        flight = await self.extract_flight_from_text(pdf_text, "pdf")
                        if flight:
                            flights.append(flight)
        
        return flights
    
    async def scan_local_files(self) -> List[Dict]:
        """Scan local PDF files in Downloads/FlightTickets"""
        flights = []
        
        for pdf_file in Path(PDF_DOWNLOAD_PATH).glob("*.pdf"):
            file_key = str(pdf_file)
            if file_key in self.processed_flights:
                continue
            
            print(f"📄 Processing: {pdf_file.name}")
            pdf_text = self.extract_pdf_data(str(pdf_file))
            flight = await self.extract_flight_from_text(pdf_text, "pdf")
            
            if flight:
                flights.append(flight)
                self.processed_flights.add(file_key)
        
        return flights
    
    async def manual_flight_input(self) -> Optional[Dict]:
        """Interactive manual flight input"""
        try:
            print("\n📋 Manual Flight Entry")
            booking_ref = input("Booking Reference: ").strip()
            airline = input("Airline (e.g., PK, EK): ").strip()
            flight_number = input("Flight Number: ").strip()
            origin = input("Origin (IATA code): ").strip()
            destination = input("Destination (IATA code): ").strip()
            passenger_name = input("Passenger Name: ").strip()
            departure = input("Departure (YYYY-MM-DD HH:MM): ").strip()
            arrival = input("Arrival (YYYY-MM-DD HH:MM): ").strip()
            cost_pkr = float(input("Cost (PKR): ") or "0")
            cost_usd = float(input("Cost (USD): ") or "0")
            
            return {
                "booking_ref": booking_ref,
                "airline": airline,
                "flight_number": flight_number,
                "origin": origin,
                "destination": destination,
                "departure": departure,
                "arrival": arrival,
                "passenger_name": passenger_name,
                "cost_pkr": cost_pkr,
                "cost_usd": cost_usd,
            }
        except Exception as e:
            print(f"❌ Input error: {e}")
            return None
    
    # ========== Sync with Cloud Backend ==========
    async def sync_flight_to_backend(self, flight: Dict) -> bool:
        """Send flight to cloud backend"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{BACKEND_URL}/flights/add",
                    json=flight,
                    timeout=10
                )
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"✅ Synced: {flight['flight_number']} (ID: {result.get('flight_id')})")
                    return True
                else:
                    print(f"❌ Sync failed: {response.text}")
                    return False
        except Exception as e:
            print(f"❌ Backend connection error: {e}")
            return False
    
    async def sync_all_flights(self, flights: List[Dict]) -> int:
        """Sync multiple flights"""
        synced = 0
        for flight in flights:
            if await self.sync_flight_to_backend(flight):
                synced += 1
            await asyncio.sleep(0.5)  # Rate limiting
        return synced
    
    # ========== Main Sync Loop ==========
    async def run_sync_cycle(self):
        """Single sync cycle - scan all sources and sync"""
        print(f"\n{'='*60}")
        print(f"🔄 Sync cycle started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}")
        
        all_flights = []
        
        # Scan all sources
        print("\n1️⃣  Scanning Outlook...")
        outlook_flights = await self.scan_outlook_flights()
        all_flights.extend(outlook_flights)
        print(f"   Found {len(outlook_flights)} flights")
        
        print("\n2️⃣  Scanning local PDF files...")
        local_flights = await self.scan_local_files()
        all_flights.extend(local_flights)
        print(f"   Found {len(local_flights)} flights")
        
        # Sync to backend
        if all_flights:
            print(f"\n3️⃣  Syncing {len(all_flights)} flights to cloud...")
            synced = await self.sync_all_flights(all_flights)
            print(f"   Successfully synced {synced}/{len(all_flights)} flights")
        else:
            print("   No new flights found")
        
        print(f"\n✅ Sync cycle completed\n")
    
    def schedule_sync(self):
        """Schedule periodic sync"""
        schedule.every(SYNC_INTERVAL_MINUTES).minutes.do(
            asyncio.run,
            self.run_sync_cycle()
        )
        
        print(f"📅 Scheduled sync every {SYNC_INTERVAL_MINUTES} minutes")
        
        while True:
            schedule.run_pending()
            time.sleep(1)

async def main():
    agent = LocalTravelAgent()
    
    # Interactive menu
    while True:
        print("\n" + "="*50)
        print("TCF TRAVEL AI - Local Agent Menu")
        print("="*50)
        print("1. Run sync cycle (Outlook + Local PDFs)")
        print("2. Manual flight entry")
        print("3. Start scheduled sync")
        print("4. Check backend connection")
        print("5. Exit")
        print("="*50)
        
        choice = input("Select option (1-5): ").strip()
        
        if choice == "1":
            await agent.run_sync_cycle()
        
        elif choice == "2":
            flight = await agent.manual_flight_input()
            if flight:
                await agent.sync_flight_to_backend(flight)
        
        elif choice == "3":
            agent.schedule_sync()
        
        elif choice == "4":
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(BACKEND_URL, timeout=5)
                    print(f"✅ Backend online: {response.json()}")
            except Exception as e:
                print(f"❌ Backend offline: {e}")
        
        elif choice == "5":
            print("👋 Goodbye!")
            break
        
        else:
            print("Invalid option")

if __name__ == "__main__":
    asyncio.run(main())
