import requests
import time
from database import SessionLocal
import models
from llm_service import extract_issue_and_resolution

# Simulated Customer Support Tickets
MOCK_TICKETS = [
    # Issue 1: Password Resets
    "I've been trying to reset my password for the last hour but the email is not arriving. I checked spam too. Agent: I see the issue. The password reset system was delayed. I've manually triggered it. To fix this next time, ensure you whitelist our domain. User: OK, got it. Thanks.",
    "Help! Can't log in and password reset link is broken. It says 'token expired' immediately. Agent: The link expires if your mail client pre-fetches it. Please copy the link and open in incognito mode. User: That worked, thanks.",
    "Password reset email never comes. Agent: Our emails were bouncing from your server. We have cleared the bounce list. Please try again. User: Working now.",
    
    # Issue 2: Billing / Double Charge
    "I was charged twice for my subscription this month. This is unacceptable! Agent: I apologize. We had a glitch with the payment gateway. I have refunded the duplicate charge. It will appear in 3-5 days. User: Thanks.",
    "My card has two charges from your company today. Agent: Sorry about that, a network timeout caused a retry. I've reversed the second charge. User: Ok.",
    "Double billed! Agent: We are aware of a double billing issue today. I have already processed your refund.",
    
    # Issue 3: App Crashing on iOS 16
    "The app keeps crashing as soon as I open it after the new update. I'm on iOS 16. Agent: This is a known issue with the latest patch on iOS 16. Please go to App Store and download the hotfix version 2.1.1. User: Installed and it works now.",
    "App crashes immediately on startup. iPhone 13. Agent: Update to version 2.1.1 from the App Store. It contains the fix. User: Thanks.",
    "Can't open the app anymore. Just a white screen and crash. Agent: Please ensure you are on version 2.1.1, which fixes this iOS issue. User: Fixed."
]

def seed():
    print("Beginning Seed Data Insertion...")
    import database
    database.Base.metadata.create_all(bind=database.engine)
    db = SessionLocal()
    
    # Clear existing for fresh start
    db.query(models.Ticket).delete()
    db.query(models.Cluster).delete()
    db.query(models.Article).delete()
    db.commit()
    
    for text in MOCK_TICKETS:
        print(f"Ingesting ticket: {text[:40]}...")
        
        # 1. Save raw
        t = models.Ticket(raw_content=text, source="seed_script")
        db.add(t)
        db.commit()
        db.refresh(t)
        
        # 2. Extract issue using our service
        extracted = extract_issue_and_resolution(text)
        t.main_problem = extracted.get("main_problem")
        t.resolution_steps = str(extracted.get("resolution_steps"))
        t.is_processed = True
        db.commit()
        
        print(f"   -> Extracted Problem: {t.main_problem}")
        
    print("Seed complete! 9 tickets ingested and extracted.")

if __name__ == "__main__":
    seed()
