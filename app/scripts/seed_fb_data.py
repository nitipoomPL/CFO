"""
AI CFO - Test Data Seeder
Creates sample data for testing Cafe and Restaurant accounts.
Run with: python -m app.scripts.seed_fb_data
"""
import random
from datetime import date, timedelta
from decimal import Decimal

from app.database import SessionLocal, engine
from app.models import Company, User, UserRole, Transaction, TransactionType, ExpenseType, Menu, MenuSale
from app.models.base import Base, generate_uuid
from app.utils.security import get_password_hash


# Cafe sample menus
CAFE_MENUS = [
    {"name": "Latte", "category": "Coffee", "selling_price": 65, "cost_per_unit": 18},
    {"name": "Cappuccino", "category": "Coffee", "selling_price": 60, "cost_per_unit": 17},
    {"name": "Americano", "category": "Coffee", "selling_price": 50, "cost_per_unit": 12},
    {"name": "Mocha", "category": "Coffee", "selling_price": 75, "cost_per_unit": 22},
    {"name": "Espresso", "category": "Coffee", "selling_price": 45, "cost_per_unit": 10},
    {"name": "Cold Brew", "category": "Coffee", "selling_price": 70, "cost_per_unit": 15},
    {"name": "Matcha Latte", "category": "Tea", "selling_price": 75, "cost_per_unit": 25},
    {"name": "Thai Tea", "category": "Tea", "selling_price": 55, "cost_per_unit": 12},
    {"name": "Green Tea", "category": "Tea", "selling_price": 45, "cost_per_unit": 8},
    {"name": "Croissant", "category": "Bakery", "selling_price": 55, "cost_per_unit": 22},
    {"name": "Cheesecake", "category": "Dessert", "selling_price": 95, "cost_per_unit": 35},
    {"name": "Brownie", "category": "Dessert", "selling_price": 65, "cost_per_unit": 20},
]

# Restaurant sample menus  
RESTAURANT_MENUS = [
    {"name": "ผัดกะเพราหมูสับ", "category": "จานหลัก", "selling_price": 60, "cost_per_unit": 22},
    {"name": "ข้าวมันไก่", "category": "จานหลัก", "selling_price": 55, "cost_per_unit": 20},
    {"name": "ต้มยำกุ้ง", "category": "ซุป", "selling_price": 120, "cost_per_unit": 45},
    {"name": "ผัดไทยกุ้งสด", "category": "จานหลัก", "selling_price": 80, "cost_per_unit": 30},
    {"name": "ส้มตำไทย", "category": "ยำ/สลัด", "selling_price": 50, "cost_per_unit": 15},
    {"name": "ลาบหมู", "category": "ยำ/สลัด", "selling_price": 65, "cost_per_unit": 25},
    {"name": "แกงเขียวหวานไก่", "category": "แกง", "selling_price": 70, "cost_per_unit": 25},
    {"name": "ปลากะพงทอดน้ำปลา", "category": "จานทะเล", "selling_price": 280, "cost_per_unit": 120},
    {"name": "ข้าวผัดปู", "category": "ข้าว", "selling_price": 120, "cost_per_unit": 50},
    {"name": "หมูปิ้ง", "category": "ของทานเล่น", "selling_price": 40, "cost_per_unit": 15},
    {"name": "ไก่ทอดไทย", "category": "ของทานเล่น", "selling_price": 75, "cost_per_unit": 28},
    {"name": "ผักบุ้งไฟแดง", "category": "ผัก", "selling_price": 45, "cost_per_unit": 12},
    {"name": "ข้าวสวย", "category": "ข้าว", "selling_price": 15, "cost_per_unit": 3},
    {"name": "น้ำเปล่า", "category": "เครื่องดื่ม", "selling_price": 15, "cost_per_unit": 3},
    {"name": "ชาเย็น", "category": "เครื่องดื่ม", "selling_price": 25, "cost_per_unit": 6},
]


def create_company_and_user(session, name, business_type, email, password):
    """Create a company and admin user."""
    from app.models.company import BusinessType
    
    # Generate slug from name
    slug = name.lower().replace(" ", "-").replace("ครัว", "kitchen").replace("คุณแม่", "mom")
    
    company_id = generate_uuid()
    company = Company(
        id=company_id,
        name=name,
        slug=slug,
        business_type=BusinessType(business_type)
    )
    session.add(company)
    session.flush()
    
    user = User(
        id=generate_uuid(),
        company_id=company_id,
        email=email,
        password_hash=get_password_hash(password),
        full_name=f"Admin {name}",
        role=UserRole.ADMIN,
        is_active=True
    )
    session.add(user)
    session.flush()
    
    return company, user


def create_sample_menus(session, company_id, menus_data):
    """Create sample menus for a company."""
    menus = []
    for data in menus_data:
        menu = Menu(
            id=generate_uuid(),
            company_id=company_id,
            name=data["name"],
            category=data["category"],
            selling_price=Decimal(str(data["selling_price"])),
            cost_per_unit=Decimal(str(data["cost_per_unit"])),
            is_active=True
        )
        session.add(menu)
        menus.append(menu)
    
    session.flush()
    return menus


def create_sample_transactions(session, company_id, is_restaurant=False):
    """Create 30 days of sample transactions."""
    from datetime import datetime
    today = date.today()
    
    for day_offset in range(30):
        current_date = today - timedelta(days=day_offset)
        current_datetime = datetime.combine(current_date, datetime.min.time())
        
        # Skip some days randomly for realism
        if random.random() < 0.1:
            continue
        
        # Daily sales (income)
        daily_sales = random.uniform(8000, 25000) if is_restaurant else random.uniform(3000, 12000)
        tx_id = generate_uuid()
        dedup = Transaction.compute_dedup_hash(
            str(company_id), str(current_date), str(round(daily_sales, 2)), "income"
        )
        session.add(Transaction(
            id=tx_id,
            company_id=company_id,
            type=TransactionType.INCOME,
            amount=Decimal(str(round(daily_sales, 2))),
            note=f"Daily sales {current_date}",
            occurred_at=current_datetime,
            dedup_hash=dedup + str(random.randint(1,9999))  # Make unique
        ))
        
        # COGS (food cost) - approximately 28-32%
        cogs = daily_sales * random.uniform(0.28, 0.32)
        tx_id2 = generate_uuid()
        dedup2 = Transaction.compute_dedup_hash(
            str(company_id), str(current_date), str(round(cogs, 2)), "expense"
        )
        session.add(Transaction(
            id=tx_id2,
            company_id=company_id,
            type=TransactionType.EXPENSE,
            expense_type=ExpenseType.COGS,
            amount=Decimal(str(round(cogs, 2))),
            note="COGS - Food cost",
            occurred_at=current_datetime,
            dedup_hash=dedup2 + str(random.randint(1,9999))
        ))
        
        # Labor (staff cost) - weekly
        if day_offset % 7 == 0:
            labor_weekly = random.uniform(15000, 30000) if is_restaurant else random.uniform(8000, 15000)
            tx_id3 = generate_uuid()
            dedup3 = Transaction.compute_dedup_hash(
                str(company_id), str(current_date), str(round(labor_weekly, 2)), "expense"
            )
            session.add(Transaction(
                id=tx_id3,
                company_id=company_id,
                type=TransactionType.EXPENSE,
                expense_type=ExpenseType.LABOR,
                amount=Decimal(str(round(labor_weekly, 2))),
                note="Weekly labor cost",
                occurred_at=current_datetime,
                dedup_hash=dedup3 + str(random.randint(1,9999))
            ))
    
    # Monthly fixed costs
    rent = random.uniform(25000, 50000) if is_restaurant else random.uniform(15000, 30000)
    rent_date = today - timedelta(days=15)
    rent_datetime = datetime.combine(rent_date, datetime.min.time())
    dedup_rent = Transaction.compute_dedup_hash(
        str(company_id), str(rent_date), str(round(rent, 2)), "expense"
    )
    session.add(Transaction(
        id=generate_uuid(),
        company_id=company_id,
        type=TransactionType.EXPENSE,
        expense_type=ExpenseType.RENT,
        amount=Decimal(str(round(rent, 2))),
        note="Monthly rent",
        occurred_at=rent_datetime,
        dedup_hash=dedup_rent + str(random.randint(1,9999))
    ))
    
    utility = random.uniform(5000, 12000)
    util_date = today - timedelta(days=10)
    util_datetime = datetime.combine(util_date, datetime.min.time())
    dedup_util = Transaction.compute_dedup_hash(
        str(company_id), str(util_date), str(round(utility, 2)), "expense"
    )
    session.add(Transaction(
        id=generate_uuid(),
        company_id=company_id,
        type=TransactionType.EXPENSE,
        expense_type=ExpenseType.UTILITY,
        amount=Decimal(str(round(utility, 2))),
        note="Utilities",
        occurred_at=util_datetime,
        dedup_hash=dedup_util + str(random.randint(1,9999))
    ))
    
    session.flush()


def create_sample_menu_sales(session, company_id, menus, is_restaurant):
    """Create sample menu sales data."""
    today = date.today()
    shifts = [1, 2, 3] if is_restaurant else [1, 2]
    channels = ["dine-in", "takeaway", "delivery"] if is_restaurant else ["dine-in", "takeaway"]
    
    for day_offset in range(30):
        current_date = today - timedelta(days=day_offset)
        
        for menu in menus:
            if random.random() < 0.3:
                continue
            
            quantity = random.randint(1, 20 if is_restaurant else 10)
            shift = random.choice(shifts)
            channel = random.choice(channels)
            revenue = float(menu.selling_price) * quantity
            
            session.add(MenuSale(
                id=generate_uuid(),
                company_id=company_id,
                menu_id=menu.id,
                quantity=quantity,
                date=current_date,
                revenue=Decimal(str(round(revenue, 2))),
                shift=shift,
                channel=channel
            ))
    
    session.flush()


def create_demo_account(session, name, email, password):
    """Create a demo company and user WITHOUT business_type (for testing setup flow)."""
    slug = name.lower().replace(" ", "-")
    
    company_id = generate_uuid()
    company = Company(
        id=company_id,
        name=name,
        slug=slug,
        business_type=None  # No business type - will trigger setup page
    )
    session.add(company)
    session.flush()
    
    user = User(
        id=generate_uuid(),
        company_id=company_id,
        email=email,
        password_hash=get_password_hash(password),
        full_name=f"Demo User",
        role=UserRole.ADMIN,
        is_active=True
    )
    session.add(user)
    session.flush()
    
    return company, user


def seed_all():
    """Main seeding function."""
    # Create tables if they don't exist
    Base.metadata.create_all(bind=engine)
    
    session = SessionLocal()
    
    try:
        print("[*] Creating test accounts...")
        
        # 1. Create Demo account (NO business_type - for testing setup flow)
        print("[DEMO] Creating Demo account (no business type)...")
        demo_company, demo_user = create_demo_account(
            session,
            name="AI CFO Demo",
            email="demo@test.com",
            password="test1234"
        )
        print(f"  [OK] Demo created: {demo_user.email} / test1234")
        print("       -> Login will show business type selection")
        
        # 2. Create Cafe account (with data)
        print("[CAFE] Creating Cafe account...")
        cafe_company, cafe_user = create_company_and_user(
            session,
            name="Moonlight Cafe",
            business_type="cafe",
            email="cafe@test.com",
            password="test1234"
        )
        cafe_menus = create_sample_menus(session, cafe_company.id, CAFE_MENUS)
        create_sample_transactions(session, cafe_company.id, is_restaurant=False)
        create_sample_menu_sales(session, cafe_company.id, cafe_menus, is_restaurant=False)
        print(f"  [OK] Cafe created: {cafe_user.email} / test1234")
        
        # 3. Create Restaurant account (with data)
        print("[REST] Creating Restaurant account...")
        rest_company, rest_user = create_company_and_user(
            session,
            name="Kitchen Mom",
            business_type="restaurant",
            email="restaurant@test.com",
            password="test1234"
        )
        rest_menus = create_sample_menus(session, rest_company.id, RESTAURANT_MENUS)
        create_sample_transactions(session, rest_company.id, is_restaurant=True)
        create_sample_menu_sales(session, rest_company.id, rest_menus, is_restaurant=True)
        print(f"  [OK] Restaurant created: {rest_user.email} / test1234")
        
        session.commit()
        print("\\n[SUCCESS] Test data seeding complete!")
        print("\\nTest Accounts:")
        print("  1. DEMO (shows type selection): demo@test.com / test1234")
        print("  2. Cafe (skip to dashboard):    cafe@test.com / test1234")
        print("  3. Restaurant (skip to dashboard): restaurant@test.com / test1234")
        
    except Exception as e:
        session.rollback()
        print(f"[ERROR] Error: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed_all()

