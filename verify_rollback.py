"""
Simple Rollback Verification Script
Tests against existing server on port 8000
"""
import sys
import os
import requests
from datetime import datetime, timedelta, timezone

sys.path.append(os.getcwd())

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Invite, UserRole, Company, User
from app.config import get_settings

BASE_URL = "http://localhost:8000/api/v1"

def check_server():
    try:
        r = requests.get("http://localhost:8000/health", timeout=2)
        print(f"Server status: {r.status_code}")
        return r.status_code == 200
    except Exception as e:
        print(f"Server not reachable: {e}")
        return False

def setup_user():
    """Create invite and register user via API"""
    settings = get_settings()
    print(f"Using DB: {settings.database_url}")
    
    engine = create_engine(settings.database_url)
    Session = sessionmaker(bind=engine)
    db = Session()
    
    email = "rollback_tester@test.com"
    password = "testpass123"
    token = "rollback-invite-token"
    
    try:
        # Check if user exists
        user = db.query(User).filter(User.email == email).first()
        if user:
            print(f"User exists: {user.id}")
            return email, password
        
        # Get or create company
        company = db.query(Company).filter(Company.slug == "test-rollback").first()
        if not company:
            company = Company(name="Test Rollback Co", slug="test-rollback")
            db.add(company)
            db.commit()
            print(f"Created company: {company.id}")
        
        # Delete old invite if exists
        old = db.query(Invite).filter(Invite.token == token).first()
        if old:
            db.delete(old)
            db.commit()
        
        # Create invite
        invite = Invite(
            token=token,
            email=email,
            role=UserRole.ADMIN,
            company_id=company.id,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1)
        )
        db.add(invite)
        db.commit()
        print(f"Created invite: {token}")
        
        # Register via API
        r = requests.post(f"{BASE_URL}/auth/register", json={
            "token": token,
            "full_name": "Rollback Tester",
            "password": password
        })
        print(f"Register response: {r.status_code} - {r.text[:200] if r.text else ''}")
        
        if r.status_code == 200:
            return email, password
        return None, None
        
    except Exception as e:
        print(f"Setup error: {e}")
        db.rollback()
        return None, None
    finally:
        db.close()

def login(email, password):
    try:
        r = requests.post(f"{BASE_URL}/auth/login", json={
            "email": email,
            "password": password
        })
        print(f"Login response: {r.status_code}")
        if r.status_code == 200:
            return r.json()["access_token"]
        print(f"Login failed: {r.text}")
        return None
    except Exception as e:
        print(f"Login error: {e}")
        return None

def test_rollback(token):
    headers = {"Authorization": f"Bearer {token}"}
    
    # Create test CSV
    csv_content = "date,amount,type,category\n2024-01-01,100,expense,Food\n2024-01-02,200,income,Sales"
    with open("test_import.csv", "w") as f:
        f.write(csv_content)
    
    try:
        # 1. Upload
        print("\n1. Uploading file...")
        with open("test_import.csv", "rb") as f:
            r = requests.post(f"{BASE_URL}/ingest/csv/upload", headers=headers, files={"file": f})
        print(f"Upload: {r.status_code}")
        if r.status_code != 200:
            print(f"Upload failed: {r.text}")
            return False
        file_id = r.json()["file_id"]
        print(f"File ID: {file_id}")
        
        # 2. Import
        print("\n2. Importing data...")
        r = requests.post(f"{BASE_URL}/ingest/csv/import", headers=headers, json={
            "file_id": file_id,
            "column_mapping": {
                "occurred_at": "date",
                "amount": "amount",
                "type": "type",
                "category": "category"
            }
        })
        print(f"Import: {r.status_code}")
        if r.status_code != 200:
            print(f"Import failed: {r.text}")
            return False
        import_id = r.json()["import_id"]
        print(f"Import ID: {import_id}")
        
        # 3. Check history
        print("\n3. Checking history...")
        r = requests.get(f"{BASE_URL}/ingest/history", headers=headers)
        print(f"History: {r.status_code}")
        if r.status_code == 200:
            items = r.json().get("items", [])
            found = next((i for i in items if i["id"] == import_id), None)
            if found:
                print(f"Found in history: status={found['status']}")
        
        # 4. Rollback
        print("\n4. Rolling back...")
        r = requests.delete(f"{BASE_URL}/ingest/{import_id}/rollback", headers=headers)
        print(f"Rollback: {r.status_code}")
        if r.status_code != 200:
            print(f"Rollback failed: {r.text}")
            return False
        
        # 5. Verify rollback
        print("\n5. Verifying rollback...")
        r = requests.get(f"{BASE_URL}/ingest/history", headers=headers)
        if r.status_code == 200:
            items = r.json().get("items", [])
            found = next((i for i in items if i["id"] == import_id), None)
            if found and found["status"] == "rolled_back":
                print("SUCCESS! Status is 'rolled_back'")
                return True
            else:
                print(f"FAILED: Status is {found['status'] if found else 'not found'}")
                return False
        return False
        
    finally:
        if os.path.exists("test_import.csv"):
            os.remove("test_import.csv")

if __name__ == "__main__":
    print("=== Rollback Verification ===\n")
    
    if not check_server():
        print("\nPlease start the server first: uvicorn app.main:app --reload")
        sys.exit(1)
    
    email, password = setup_user()
    if not email:
        print("Failed to setup user")
        sys.exit(1)
    
    token = login(email, password)
    if not token:
        print("Failed to login")
        sys.exit(1)
    
    print("Authenticated successfully!\n")
    
    if test_rollback(token):
        print("\n=== VERIFICATION PASSED ===")
    else:
        print("\n=== VERIFICATION FAILED ===")
