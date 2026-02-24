"""Quick script to check password verification."""
from app.database import SessionLocal
from app.models import User
from app.utils.security import verify_password

db = SessionLocal()
users = db.query(User).all()

print("Password verification tests:")
for u in users:
    print(f"\nUser: {u.email}")
    print(f"  Hash starts with: {u.password_hash[:30]}...")
    print(f"  verify('demo123'): {verify_password('demo123', u.password_hash)}")
    print(f"  verify('password123'): {verify_password('password123', u.password_hash)}")
    print(f"  verify('admin123'): {verify_password('admin123', u.password_hash)}")
    print(f"  verify('test123'): {verify_password('test123', u.password_hash)}")

db.close()
