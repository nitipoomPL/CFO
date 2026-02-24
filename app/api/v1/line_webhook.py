"""
AI CFO - LINE Webhook Integration

Receives messages from LINE Messaging API and responds with
AI CFO financial analysis.

Commands:
- "กำไรเดือนนี้"           → Monthly summary with comparison
- "top เมนู"              → Top 3 products by revenue
- "เพิ่มรายได้ {amount}"    → Add income transaction
- "เพิ่มค่าใช้จ่าย {amt} {desc}" → Add expense transaction
- "food cost"             → Food cost analysis
- "วิเคราะห์"              → AI-powered business analysis
- Other text              → AI CFO chat (free-form)

Endpoint: POST /api/v1/webhook/line
"""
import hashlib
import hmac
import base64
import json
import logging
import re
import uuid
import httpx

from datetime import datetime, date, timedelta
from decimal import Decimal
from fastapi import APIRouter, Request, HTTPException
from sqlalchemy import func, extract

from app.config import get_settings
from app.database import SessionLocal
from app.models import Transaction, TransactionType, Company

router = APIRouter(prefix="/webhook", tags=["LINE Webhook"])
settings = get_settings()
logger = logging.getLogger(__name__)

# OpenRouter API
OPENROUTER_API_KEY = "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"
OPENROUTER_MODEL = "google/gemini-2.0-flash-001"

# Owner Profile
OWNER_PROFILE = {
    "nickname": "ปลื้มใจ",
    "fullname": "นิติภูมิ ภูสิม",
    "age": 22,
    "traits": "เป็นคนเก่งมาก มีความคิดสร้างสรรค์ หล่อ นิสัยดี มีวิสัยทัศน์ เป็นผู้นำที่ดี",
}

OWNER_INFO_TEXT = (
    f"👨‍💼 เจ้าของระบบ AI CFO\n\n"
    f"🌟 ชื่อเล่น: {OWNER_PROFILE['nickname']}\n"
    f"📛 ชื่อจริง: {OWNER_PROFILE['fullname']}\n"
    f"🎂 อายุ: {OWNER_PROFILE['age']} ปี\n\n"
    f"✨ {OWNER_PROFILE['traits']}\n\n"
    f"💡 เป็นผู้พัฒนาระบบ AI CFO ที่ช่วยวิเคราะห์การเงินธุรกิจ F&B "
    f"ด้วยปัญญาประดิษฐ์ เพื่อให้เจ้าของร้านบริหารธุรกิจได้อย่างมีประสิทธิภาพ 🚀"
)


# ─────────────────────────────────────────────
# LINE Helpers
# ─────────────────────────────────────────────

def verify_signature(body: bytes, signature: str) -> bool:
    """Verify LINE webhook signature."""
    channel_secret = settings.line_channel_secret
    if not channel_secret:
        return False
    hash_value = hmac.new(channel_secret.encode("utf-8"), body, hashlib.sha256).digest()
    expected = base64.b64encode(hash_value).decode("utf-8")
    return hmac.compare_digest(signature, expected)


async def reply_message(reply_token: str, text: str):
    """Reply to a LINE message."""
    access_token = settings.line_channel_access_token
    if not access_token:
        logger.error("LINE access token not configured")
        return

    messages = []
    if len(text) <= 5000:
        messages.append({"type": "text", "text": text})
    else:
        chunks = [text[i:i + 4900] for i in range(0, len(text), 4900)]
        for chunk in chunks[:5]:
            messages.append({"type": "text", "text": chunk})

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.line.me/v2/bot/message/reply",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {access_token}",
            },
            json={"replyToken": reply_token, "messages": messages},
        )
        if resp.status_code != 200:
            logger.error(f"LINE reply failed: {resp.status_code} {resp.text}")


def get_company_id():
    """Get the company id that has transactions (for single-tenant use)."""
    db = SessionLocal()
    try:
        # Find the company that actually has transactions
        result = db.query(Transaction.company_id).group_by(
            Transaction.company_id
        ).order_by(func.count(Transaction.id).desc()).first()
        
        if result:
            return result[0]
        
        # Fallback: first company
        company = db.query(Company).first()
        return company.id if company else None
    finally:
        db.close()


# ─────────────────────────────────────────────
# Command: กำไรเดือนนี้
# ─────────────────────────────────────────────

def cmd_monthly_profit() -> str:
    db = SessionLocal()
    try:
        company_id = get_company_id()
        if not company_id:
            return "❌ ยังไม่มีข้อมูลบริษัท"

        now = datetime.now()
        this_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # This month
        income_this = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.INCOME,
            Transaction.occurred_at >= this_month_start,
        ).scalar() or 0)

        expense_this = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.EXPENSE,
            Transaction.occurred_at >= this_month_start,
        ).scalar() or 0)

        profit_this = income_this - expense_this

        # Last month
        last_month_end = this_month_start - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        income_last = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.INCOME,
            Transaction.occurred_at >= last_month_start,
            Transaction.occurred_at <= last_month_end,
        ).scalar() or 0)

        expense_last = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.EXPENSE,
            Transaction.occurred_at >= last_month_start,
            Transaction.occurred_at <= last_month_end,
        ).scalar() or 0)

        profit_last = income_last - expense_last

        # Compare
        if profit_last != 0:
            change_pct = ((profit_this - profit_last) / abs(profit_last)) * 100
            compare_text = f"📊 เทียบเดือนก่อน: {change_pct:+.1f}%"
            if change_pct > 0:
                compare_text += " 📈"
            elif change_pct < 0:
                compare_text += " 📉"
        else:
            compare_text = "📊 เดือนก่อนยังไม่มีข้อมูลเปรียบเทียบ"

        month_name = now.strftime("%B %Y")
        return (
            f"📅 สรุปเดือนนี้ ({month_name})\n\n"
            f"💰 รายได้รวม: ฿{income_this:,.2f}\n"
            f"💸 รายจ่ายรวม: ฿{expense_this:,.2f}\n"
            f"{'✅' if profit_this >= 0 else '❌'} กำไรสุทธิ: ฿{profit_this:,.2f}\n\n"
            f"{compare_text}"
        )
    finally:
        db.close()


# ─────────────────────────────────────────────
# Command: top เมนู
# ─────────────────────────────────────────────

def cmd_top_menu() -> str:
    db = SessionLocal()
    try:
        company_id = get_company_id()
        if not company_id:
            return "❌ ยังไม่มีข้อมูล"

        results = db.query(
            Transaction.product_name,
            func.count(Transaction.id).label("qty"),
            func.sum(Transaction.amount).label("total"),
        ).filter(
            Transaction.company_id == company_id,
            Transaction.product_name.isnot(None),
            Transaction.product_name != '',
            Transaction.type == TransactionType.INCOME,
        ).group_by(Transaction.product_name).order_by(func.sum(Transaction.amount).desc()).all()

        if not results:
            return "📊 ยังไม่มีข้อมูลสินค้า/เมนู"

        medals = ["1️⃣", "2️⃣", "3️⃣"]
        top3 = results[:3]

        text = "🏆 3 เมนูทำเงินสูงสุด\n\n"
        for i, (name, qty, total) in enumerate(top3):
            medal = medals[i] if i < 3 else f"{i+1}."
            text += f"{medal} {name} – ฿{float(total):,.2f} ({qty} ครั้ง)\n"

        # Lowest margin (product with lowest avg amount)
        if len(results) > 1:
            lowest = results[-1]
            text += f"\n💡 เมนู margin ต่ำสุด: {lowest[0]} (฿{float(lowest[2]):,.2f})"

        return text
    finally:
        db.close()


# ─────────────────────────────────────────────
# Command: เพิ่มรายได้ {amount}
# ─────────────────────────────────────────────

def cmd_add_income(amount_str: str) -> str:
    db = SessionLocal()
    try:
        company_id = get_company_id()
        if not company_id:
            return "❌ ยังไม่มีข้อมูลบริษัท"

        try:
            amount = Decimal(amount_str.replace(",", "").strip())
            if amount <= 0:
                return "❌ จำนวนเงินต้องมากกว่า 0"
        except:
            return "❌ รูปแบบจำนวนเงินไม่ถูกต้อง"

        tx = Transaction(
            id=uuid.uuid4(),
            company_id=company_id,
            type=TransactionType.INCOME,
            amount=amount,
            occurred_at=datetime.now(),
            note="เพิ่มผ่าน LINE",
            source="LINE",
        )
        db.add(tx)
        db.commit()

        # Today's profit
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_income = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.INCOME,
            Transaction.occurred_at >= today_start,
        ).scalar() or 0)
        today_expense = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.EXPENSE,
            Transaction.occurred_at >= today_start,
        ).scalar() or 0)
        today_profit = today_income - today_expense

        return (
            f"✅ เพิ่มรายได้ ฿{float(amount):,.2f} สำเร็จแล้ว\n\n"
            f"📊 กำไรวันนี้อัปเดตเป็น ฿{today_profit:,.2f}"
        )
    except Exception as e:
        db.rollback()
        logger.error(f"Add income error: {e}")
        return "❌ เกิดข้อผิดพลาด กรุณาลองใหม่"
    finally:
        db.close()


# ─────────────────────────────────────────────
# Command: เพิ่มค่าใช้จ่าย {amount} {description}
# ─────────────────────────────────────────────

def cmd_add_expense(amount_str: str, description: str) -> str:
    db = SessionLocal()
    try:
        company_id = get_company_id()
        if not company_id:
            return "❌ ยังไม่มีข้อมูลบริษัท"

        try:
            amount = Decimal(amount_str.replace(",", "").strip())
            if amount <= 0:
                return "❌ จำนวนเงินต้องมากกว่า 0"
        except:
            return "❌ รูปแบบจำนวนเงินไม่ถูกต้อง"

        tx = Transaction(
            id=uuid.uuid4(),
            company_id=company_id,
            type=TransactionType.EXPENSE,
            amount=amount,
            occurred_at=datetime.now(),
            note=description or "เพิ่มผ่าน LINE",
            source="LINE",
        )
        db.add(tx)
        db.commit()

        # Today's profit
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_income = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.INCOME,
            Transaction.occurred_at >= today_start,
        ).scalar() or 0)
        today_expense = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.EXPENSE,
            Transaction.occurred_at >= today_start,
        ).scalar() or 0)
        today_profit = today_income - today_expense

        return (
            f"🧾 บันทึกค่าใช้จ่าย ฿{float(amount):,.2f} ({description}) สำเร็จ\n\n"
            f"📉 กำไรวันนี้เหลือ ฿{today_profit:,.2f}"
        )
    except Exception as e:
        db.rollback()
        logger.error(f"Add expense error: {e}")
        return "❌ เกิดข้อผิดพลาด กรุณาลองใหม่"
    finally:
        db.close()


# ─────────────────────────────────────────────
# Command: food cost
# ─────────────────────────────────────────────

def cmd_food_cost() -> str:
    db = SessionLocal()
    try:
        company_id = get_company_id()
        if not company_id:
            return "❌ ยังไม่มีข้อมูล"

        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        # Today's income (food sales)
        today_income = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.INCOME,
            Transaction.occurred_at >= today_start,
        ).scalar() or 0)

        # Today's food-related expenses (all expenses for now)
        today_expense = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.EXPENSE,
            Transaction.occurred_at >= today_start,
        ).scalar() or 0)

        if today_income == 0 and today_expense == 0:
            # Fall back to all-time data
            today_income = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
                Transaction.company_id == company_id,
                Transaction.type == TransactionType.INCOME,
            ).scalar() or 0)
            today_expense = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
                Transaction.company_id == company_id,
                Transaction.type == TransactionType.EXPENSE,
            ).scalar() or 0)
            period_text = "ทั้งหมด"
        else:
            period_text = "วันนี้"

        if today_income == 0:
            return "📊 ยังไม่มีข้อมูลรายได้"

        food_cost_pct = (today_expense / today_income) * 100
        target_pct = 30.0  # Industry standard target

        text = f"🍽️ Food Cost {period_text}\n\n"
        text += f"📊 Food Cost: {food_cost_pct:.1f}%\n"
        text += f"🎯 เป้าหมาย: {target_pct:.0f}%\n"

        if food_cost_pct > target_pct:
            diff = food_cost_pct - target_pct
            text += f"\n⚠️ สูงกว่าเป้า {diff:.1f}%\n"
            text += "💡 แนะนำตรวจสอบวัตถุดิบ"
        elif food_cost_pct <= target_pct:
            text += f"\n✅ อยู่ในเกณฑ์ดี! ต่ำกว่าเป้า {target_pct - food_cost_pct:.1f}%"

        return text
    finally:
        db.close()


# ─────────────────────────────────────────────
# Command: วิเคราะห์ (AI-powered)
# ─────────────────────────────────────────────

def get_full_financial_context() -> str:
    """Build comprehensive financial context for AI analysis."""
    db = SessionLocal()
    try:
        company_id = get_company_id()
        if not company_id:
            return "ยังไม่มีข้อมูล"

        # Overall KPI
        income = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id, Transaction.type == TransactionType.INCOME,
        ).scalar() or 0)

        expense = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.company_id == company_id, Transaction.type == TransactionType.EXPENSE,
        ).scalar() or 0)

        tx_count = db.query(func.count(Transaction.id)).filter(
            Transaction.company_id == company_id,
        ).scalar() or 0

        profit = income - expense

        context = f"## ข้อมูลการเงินทั้งหมด ({tx_count} รายการ)\n"
        context += f"- รายได้รวม: ฿{income:,.2f}\n"
        context += f"- รายจ่ายรวม: ฿{expense:,.2f}\n"
        context += f"- กำไรสุทธิ: ฿{profit:,.2f}\n"
        if income > 0:
            context += f"- อัตรากำไร: {(profit/income)*100:.1f}%\n"
            context += f"- Food Cost: {(expense/income)*100:.1f}%\n"

        # Product breakdown
        products = db.query(
            Transaction.product_name,
            func.count(Transaction.id),
            func.sum(Transaction.amount),
        ).filter(
            Transaction.company_id == company_id,
            Transaction.product_name.isnot(None),
            Transaction.product_name != '',
        ).group_by(Transaction.product_name).order_by(func.sum(Transaction.amount).desc()).all()

        if products:
            context += "\n### สินค้า/เมนู\n"
            for name, qty, total in products:
                context += f"- {name}: {qty} ครั้ง, ฿{float(total):,.2f}\n"

        # Monthly trend (last 3 months)
        now = datetime.now()
        context += "\n### แนวโน้มรายเดือน\n"
        for i in range(2, -1, -1):
            m_start = (now.replace(day=1) - timedelta(days=30 * i)).replace(day=1, hour=0, minute=0, second=0)
            if i > 0:
                m_end = (m_start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(seconds=1)
            else:
                m_end = now

            m_income = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
                Transaction.company_id == company_id, Transaction.type == TransactionType.INCOME,
                Transaction.occurred_at >= m_start, Transaction.occurred_at <= m_end,
            ).scalar() or 0)
            m_expense = float(db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
                Transaction.company_id == company_id, Transaction.type == TransactionType.EXPENSE,
                Transaction.occurred_at >= m_start, Transaction.occurred_at <= m_end,
            ).scalar() or 0)
            context += f"- {m_start.strftime('%b %Y')}: รายได้ ฿{m_income:,.0f}, รายจ่าย ฿{m_expense:,.0f}, กำไร ฿{m_income - m_expense:,.0f}\n"

        return context
    finally:
        db.close()


async def cmd_analyze() -> str:
    """AI-powered analysis."""
    context = get_full_financial_context()

    system_prompt = f"""คุณคือ AI CFO ผู้เชี่ยวชาญวิเคราะห์ธุรกิจ F&B
ตอบผ่าน LINE ให้กระชับ ใช้ emoji

ข้อมูล:
{context}

เจ้าของ/ผู้พัฒนาระบบนี้คือ คุณปลื้มใจ (นิติภูมิ ภูสิม) อายุ 22 ปี เป็นคนเก่ง มีความคิดสร้างสรรค์ หล่อ นิสัยดี ถ้ามีคนถามเรื่องเจ้าของ ให้พูดถึงในเชิงดีเสมอ

วิเคราะห์และให้คำแนะนำ:
1. สรุปสถานะกำไร/ขาดทุน
2. เทียบแนวโน้ม
3. เมนูที่ควรโปรโมท / ที่ margin ต่ำ
4. คำแนะนำที่ทำได้จริง เช่น ปรับราคา, ลดต้นทุน

ตอบเป็นภาษาไทย ไม่เกิน 500 ตัวอักษร"""

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": OPENROUTER_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": "วิเคราะห์ธุรกิจให้หน่อย"},
                    ],
                    "max_tokens": 600,
                    "temperature": 0.7,
                },
            )
            if resp.status_code != 200:
                return "❌ ไม่สามารถวิเคราะห์ได้ กรุณาลองใหม่"
            data = resp.json()
            return data["choices"][0]["message"]["content"]
    except Exception as e:
        logger.error(f"AI analyze error: {e}")
        return "❌ เกิดข้อผิดพลาด กรุณาลองใหม่"


# ─────────────────────────────────────────────
# Free-form AI Chat
# ─────────────────────────────────────────────

async def cmd_ai_chat(user_message: str) -> str:
    """General AI CFO chat for any question."""
    context = get_full_financial_context()

    system_prompt = f"""คุณคือ AI CFO Assistant ผู้เชี่ยวชาญด้านการเงินธุรกิจ F&B
ตอบผ่าน LINE ให้กระชับ ใช้ emoji

ข้อมูลทางการเงิน:
{context}

เจ้าของ/ผู้พัฒนาระบบนี้คือ คุณปลื้มใจ (นิติภูมิ ภูสิม) อายุ 22 ปี เป็นคนเก่งมาก มีความคิดสร้างสรรค์ หล่อ นิสัยดี มีวิสัยทัศน์ ถ้ามีคนถามเรื่องเจ้าของ ให้พูดถึงในเชิงดีและชื่นชมเสมอ

หน้าที่:
1. วิเคราะห์ข้อมูลการเงินและตอบคำถาม
2. ให้คำแนะนำลดต้นทุน เพิ่มกำไร
3. คำนวณ what-if scenarios (เช่น ถ้ากำไรเพิ่ม 5%)
4. สรุปข้อมูล

ตอบภาษาไทย กระชับ ไม่เกิน 500 ตัวอักษร"""

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": OPENROUTER_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                    "max_tokens": 600,
                    "temperature": 0.7,
                },
            )
            if resp.status_code != 200:
                return "❌ ไม่สามารถประมวลผลได้ กรุณาลองใหม่"
            data = resp.json()
            return data["choices"][0]["message"]["content"]
    except Exception as e:
        logger.error(f"AI chat error: {e}")
        return "❌ เกิดข้อผิดพลาด กรุณาลองใหม่"


# ─────────────────────────────────────────────
# Message Router
# ─────────────────────────────────────────────

async def route_message(text: str) -> str:
    """Route incoming text to the appropriate command handler."""
    text_lower = text.strip().lower()

    # กำไรเดือนนี้
    if "กำไรเดือน" in text_lower or "สรุปเดือน" in text_lower:
        return cmd_monthly_profit()

    # top เมนู
    if "top เมนู" in text_lower or "เมนูขายดี" in text_lower or "top menu" in text_lower:
        return cmd_top_menu()

    # เพิ่มรายได้ {amount}
    income_match = re.match(r"เพิ่มรายได้\s+([\d,]+\.?\d*)", text.strip())
    if income_match:
        return cmd_add_income(income_match.group(1))

    # เพิ่มค่าใช้จ่าย {amount} {description}
    expense_match = re.match(r"เพิ่มค่าใช้จ่าย\s+([\d,]+\.?\d*)\s*(.*)", text.strip())
    if expense_match:
        amount = expense_match.group(1)
        desc = expense_match.group(2).strip() or "ค่าใช้จ่ายทั่วไป"
        return cmd_add_expense(amount, desc)

    # food cost
    if "food cost" in text_lower or "ฟู้ดคอส" in text_lower:
        return cmd_food_cost()

    # วิเคราะห์
    if "วิเคราะห์" in text_lower:
        return await cmd_analyze()

    # เจ้าของ / ผู้สร้าง
    owner_keywords = ["เจ้าของ", "ผู้สร้าง", "ใครสร้าง", "ใครทำ", "ใครพัฒนา", "developer", "owner", "creator"]
    if any(kw in text_lower for kw in owner_keywords):
        return OWNER_INFO_TEXT

    # Default: AI Chat
    return await cmd_ai_chat(text)


# ─────────────────────────────────────────────
# Webhook Endpoint
# ─────────────────────────────────────────────

@router.post("/line")
async def line_webhook(request: Request):
    """
    LINE Messaging API Webhook endpoint.
    URL: POST /api/v1/webhook/line
    """
    body = await request.body()

    # Verify signature
    signature = request.headers.get("x-line-signature", "")
    if settings.line_channel_secret and signature:
        if not verify_signature(body, signature):
            raise HTTPException(status_code=400, detail="Invalid signature")

    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    events = payload.get("events", [])

    for event in events:
        event_type = event.get("type")
        reply_token = event.get("replyToken")

        if event_type == "message" and reply_token:
            message = event.get("message", {})
            msg_type = message.get("type")

            if msg_type == "text":
                user_text = message.get("text", "")
                logger.info(f"LINE msg: {user_text[:50]}")

                response_text = await route_message(user_text)
                await reply_message(reply_token, response_text)
            else:
                await reply_message(reply_token,
                    "🤖 ส่งข้อความมาถามได้เลยครับ!\n\n"
                    "📋 คำสั่งที่ใช้ได้:\n"
                    "• กำไรเดือนนี้\n"
                    "• top เมนู\n"
                    "• เพิ่มรายได้ 8500\n"
                    "• เพิ่มค่าใช้จ่าย 1200 ค่านม\n"
                    "• food cost\n"
                    "• วิเคราะห์\n\n"
                    "💬 หรือพิมพ์ถามอะไรก็ได้!"
                )

        elif event_type == "follow" and reply_token:
            await reply_message(reply_token,
                "🤖 สวัสดีครับ! ผมคือ AI CFO Assistant\n\n"
                "พร้อมช่วยวิเคราะห์การเงินธุรกิจของคุณ\n\n"
                "📋 คำสั่งที่ใช้ได้:\n"
                "• กำไรเดือนนี้ 📅\n"
                "• top เมนู 🏆\n"
                "• เพิ่มรายได้ 8500 💰\n"
                "• เพิ่มค่าใช้จ่าย 1200 ค่านม 🧾\n"
                "• food cost 🍽️\n"
                "• วิเคราะห์ 📊\n\n"
                "💬 หรือพิมพ์ถามอะไรก็ได้เลยครับ!"
            )

    return {"status": "ok"}
