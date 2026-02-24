"""
Create a test user for development/testing.
"""
import sys
sys.path.insert(0, '.')

from uuid import uuid4
from app.database import SessionLocal
from app.models import User, Company, UserRole
from app.utils.security import get_password_hash

def create_test_user():
    db = SessionLocal()
    try:
        # Check if test user exists
        existing = db.query(User).filter(User.email == "admin@test.com").first()
        if existing:
            print("Test user already exists!")
            print(f"Email: admin@test.com")
            print(f"Password: Admin123!")
            return
        
        # Create company
        company = Company(
            id=uuid4(),
            name="Test Company",
            slug="test-company",
            currency="THB",
            timezone="Asia/Bangkok",
        )
        db.add(company)
        db.flush()
        
        # Create admin user
        user = User(
            id=uuid4(),
            email="admin@test.com",
            password_hash=get_password_hash("Admin123!"),
            full_name="Test Admin",
            role=UserRole.ADMIN,
            company_id=company.id,
            is_active=True,
        )
        db.add(user)
        db.commit()
        
        print("=" * 50)
        print("✅ Test user created successfully!")
        print("=" * 50)
        print(f"Email:    admin@test.com")
        print(f"Password: Admin123!")
        print(f"Company:  Test Company")
        print("=" * 50)
        
    except Exception as e:
        db.rollback()
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    create_test_user()
