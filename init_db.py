"""
Initialize database and create test users.
Run this script to set up the database for local development.
"""
import sys
sys.path.insert(0, '.')

from app.database import engine, SessionLocal
from app.models import Base, User, Company, UserRole
from app.utils.security import get_password_hash

def main():
    print("Initializing database...")
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    print("[OK] Tables created")
    
    db = SessionLocal()
    
    try:
        # 1. Create/Get Company
        company = db.query(Company).filter_by(slug="demo-company").first()
        if not company:
            company = Company(
                name="Demo Company",
                slug="demo-company",
                timezone="Asia/Bangkok",
                currency="THB",
            )
            db.add(company)
            db.flush()
            print(f"[OK] Created company: {company.name}")
        else:
            print(f"[OK] Found existing company: {company.name}")
            
        # 2. Upsert Users
        users_data = [
            {
                "email": "admin@acfo.com",
                "password": "admin123",
                "name": "Admin User",
                "role": UserRole.ADMIN
            },
            {
                "email": "admin@aicfo.com", # Matching docs
                "password": "admin123",
                "name": "Admin User (Docs)",
                "role": UserRole.ADMIN
            },
            {
                "email": "demo@demo-company.com",
                "password": "demo123",
                "name": "Demo User",
                "role": UserRole.USER
            }
        ]
        
        for u_data in users_data:
            user = db.query(User).filter_by(email=u_data["email"]).first()
            if not user:
                user = User(
                    email=u_data["email"],
                    password_hash=get_password_hash(u_data["password"]),
                    full_name=u_data["name"],
                    role=u_data["role"],
                    company_id=company.id,
                    is_active=True,
                )
                db.add(user)
                print(f"[OK] Created user: {u_data['email']}")
            else:
                # Force update role and company
                user.role = u_data["role"]
                user.company_id = company.id
                user.is_active = True
                # user.full_name = u_data["name"] # Optional
                print(f"[OK] Updated existing user: {u_data['email']} (Role: {u_data['role'].value}, Company: {company.id})")
            
        db.commit()
        
        print("")
        print("=== Database initialized successfully! ===")
        print("")
        print("Test credentials:")
        print("  1. Email: admin@acfo.com     Pass: admin123  (Recommended)")
        print("  2. Email: admin@aicfo.com    Pass: admin123")
        
    except Exception as e:
        db.rollback()
        import traceback
        print(f"[ERROR] {e}")
        traceback.print_exc()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()
