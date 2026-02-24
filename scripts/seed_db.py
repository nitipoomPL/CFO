"""
AI CFO - Database Seeder

Creates initial platform admin and sample company for development.
Run with: python scripts/seed_db.py
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from uuid import uuid4
from app.database import SessionLocal
from app.models import Company, User, UserRole, Category
from app.utils.security import get_password_hash


def seed_database():
    """Seed database with initial data."""
    db = SessionLocal()
    
    try:
        # Check if platform admin exists
        existing_admin = db.query(User).filter(
            User.role == UserRole.PLATFORM_ADMIN
        ).first()
        
        if existing_admin:
            print("Platform admin already exists. Skipping seed.")
            return
        
        # Create platform admin
        platform_admin = User(
            id=uuid4(),
            email="admin@aicfo.com",
            password_hash=get_password_hash("admin123!"),
            full_name="Platform Administrator",
            role=UserRole.PLATFORM_ADMIN,
            company_id=None,
            is_active=True,
        )
        db.add(platform_admin)
        print(f"Created platform admin: admin@aicfo.com / admin123!")
        
        # Create sample company
        sample_company = Company(
            id=uuid4(),
            name="Demo Company",
            slug="demo-company",
            timezone="Asia/Bangkok",
            currency="THB",
        )
        db.add(sample_company)
        print(f"Created company: Demo Company (demo-company)")
        
        # Create company admin
        company_admin = User(
            id=uuid4(),
            email="demo@demo-company.com",
            password_hash=get_password_hash("demo123!"),
            full_name="Demo Admin",
            role=UserRole.ADMIN,
            company_id=sample_company.id,
            is_active=True,
        )
        db.add(company_admin)
        print(f"Created company admin: demo@demo-company.com / demo123!")
        
        # Create sample categories
        categories = [
            Category(company_id=sample_company.id, name="Sales Revenue", type="income", color="#22C55E"),
            Category(company_id=sample_company.id, name="Service Income", type="income", color="#10B981"),
            Category(company_id=sample_company.id, name="Salaries", type="expense", color="#EF4444"),
            Category(company_id=sample_company.id, name="Office Rent", type="expense", color="#F59E0B"),
            Category(company_id=sample_company.id, name="Utilities", type="expense", color="#6366F1"),
            Category(company_id=sample_company.id, name="Marketing", type="expense", color="#8B5CF6"),
            Category(company_id=sample_company.id, name="Supplies", type="expense", color="#EC4899"),
        ]
        for cat in categories:
            db.add(cat)
        print(f"Created {len(categories)} sample categories")
        
        db.commit()
        print("\nDatabase seeded successfully!")
        print("\n--- Login Credentials ---")
        print("Platform Admin: admin@aicfo.com / admin123!")
        print("Demo User: demo@demo-company.com / demo123!")
        
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
