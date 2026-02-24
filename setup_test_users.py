"""
Setup test users for AI CFO application.
This script creates users for testing the business setup flow.
"""
import sys
sys.path.insert(0, '.')

from app.database import engine, SessionLocal
from app.models import Base, User, Company, UserRole, BusinessType
from app.utils.security import get_password_hash

def main():
    print("Setting up test users...")
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # 1. Create Demo Company (NO business type - needs setup)
        demo_company = db.query(Company).filter_by(name="AI CFO Demo").first()
        if not demo_company:
            demo_company = Company(
                name="AI CFO Demo",
                slug="ai-cfo-demo",
                timezone="Asia/Bangkok",
                currency="THB",
                business_type=None,  # Needs setup!
            )
            db.add(demo_company)
            db.flush()
            print(f"[NEW] Created company: {demo_company.name} (needs setup)")
        else:
            # Reset business type for testing
            demo_company.business_type = None
            print(f"[RESET] Company: {demo_company.name} (business_type reset to None)")
        
        # 2. Create Cafe Company
        cafe_company = db.query(Company).filter_by(name="Moonlight Cafe").first()
        if not cafe_company:
            cafe_company = Company(
                name="Moonlight Cafe",
                slug="moonlight-cafe",
                timezone="Asia/Bangkok",
                currency="THB",
                business_type=BusinessType.CAFE,
            )
            db.add(cafe_company)
            db.flush()
            print(f"[NEW] Created company: {cafe_company.name} (Cafe)")
        else:
            cafe_company.business_type = BusinessType.CAFE
            print(f"[OK] Company: {cafe_company.name} (Cafe)")
        
        # 3. Create Restaurant Company
        restaurant_company = db.query(Company).filter_by(name="Kitchen Mom").first()
        if not restaurant_company:
            restaurant_company = Company(
                name="Kitchen Mom",
                slug="kitchen-mom",
                timezone="Asia/Bangkok",
                currency="THB",
                business_type=BusinessType.RESTAURANT,
            )
            db.add(restaurant_company)
            db.flush()
            print(f"[NEW] Created company: {restaurant_company.name} (Restaurant)")
        else:
            restaurant_company.business_type = BusinessType.RESTAURANT
            print(f"[OK] Company: {restaurant_company.name} (Restaurant)")
        
        db.flush()
        
        # 4. Create Users
        test_password = "test123"
        password_hash = get_password_hash(test_password)
        
        users_config = [
            {
                "email": "demo@test.com",
                "name": "Demo User",
                "company": demo_company,
                "role": UserRole.ADMIN,
            },
            {
                "email": "cafe@test.com",
                "name": "Cafe Owner",
                "company": cafe_company,
                "role": UserRole.ADMIN,
            },
            {
                "email": "restaurant@test.com",
                "name": "Restaurant Owner",
                "company": restaurant_company,
                "role": UserRole.ADMIN,
            },
        ]
        
        for cfg in users_config:
            user = db.query(User).filter_by(email=cfg["email"]).first()
            if not user:
                user = User(
                    email=cfg["email"],
                    password_hash=password_hash,
                    full_name=cfg["name"],
                    role=cfg["role"],
                    company_id=cfg["company"].id,
                    is_active=True,
                )
                db.add(user)
                print(f"[NEW] Created user: {cfg['email']}")
            else:
                # Update password hash and company
                user.password_hash = password_hash
                user.company_id = cfg["company"].id
                user.is_active = True
                print(f"[UPDATED] User: {cfg['email']}")
        
        db.commit()
        
        print("")
        print("=" * 50)
        print("TEST USERS READY!")
        print("=" * 50)
        print("")
        print("All users have password: test123")
        print("")
        print("1. demo@test.com      -> Needs business setup (will see setup page)")
        print("2. cafe@test.com      -> Cafe business (goes to dashboard)")
        print("3. restaurant@test.com -> Restaurant business (goes to dashboard)")
        print("")
        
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
