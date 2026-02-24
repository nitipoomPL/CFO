"""
AI CFO - F&B Analytics Service
Analytics functions for Food & Beverage businesses.
"""
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from datetime import date, timedelta
from decimal import Decimal
from typing import Optional, List, Dict, Any

from app.models import Transaction, TransactionType, ExpenseType, Menu, MenuSale, Company


def calculate_food_cost_percent(
    db: Session,
    company_id: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> Dict[str, Any]:
    """
    Calculate Food Cost Percentage.
    Formula: (COGS / Total Revenue) * 100
    Industry target: 28-35% for restaurants, 25-30% for cafes
    """
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    # Get COGS (expense with expense_type = COGS)
    cogs_result = db.execute(
        select(func.sum(Transaction.amount)).where(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.EXPENSE,
            Transaction.expense_type == ExpenseType.COGS,
            Transaction.occurred_at >= start_date,
            Transaction.occurred_at < end_date + timedelta(days=1)
        )
    )
    cogs = float(cogs_result.scalar() or 0)
    
    # Get total revenue
    revenue_result = db.execute(
        select(func.sum(Transaction.amount)).where(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.INCOME,
            Transaction.occurred_at >= start_date,
            Transaction.occurred_at < end_date + timedelta(days=1)
        )
    )
    revenue = float(revenue_result.scalar() or 0)
    
    food_cost_percent = (cogs / revenue * 100) if revenue > 0 else 0
    
    return {
        "food_cost_percent": round(food_cost_percent, 1),
        "cogs": cogs,
        "revenue": revenue,
        "status": "good" if food_cost_percent < 30 else "warning" if food_cost_percent < 35 else "critical"
    }


def calculate_labor_percent(
    db: Session,
    company_id: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> Dict[str, Any]:
    """
    Calculate Labor Cost Percentage.
    Formula: (Labor Cost / Total Revenue) * 100
    Industry target: 25-35%
    """
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    # Get Labor costs
    labor_result = db.execute(
        select(func.sum(Transaction.amount)).where(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.EXPENSE,
            Transaction.expense_type == ExpenseType.LABOR,
            Transaction.occurred_at >= start_date,
            Transaction.occurred_at < end_date + timedelta(days=1)
        )
    )
    labor = float(labor_result.scalar() or 0)
    
    # Get total revenue
    revenue_result = db.execute(
        select(func.sum(Transaction.amount)).where(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.INCOME,
            Transaction.occurred_at >= start_date,
            Transaction.occurred_at < end_date + timedelta(days=1)
        )
    )
    revenue = float(revenue_result.scalar() or 0)
    
    labor_percent = (labor / revenue * 100) if revenue > 0 else 0
    
    return {
        "labor_percent": round(labor_percent, 1),
        "labor_cost": labor,
        "revenue": revenue,
        "status": "good" if labor_percent < 30 else "warning" if labor_percent < 35 else "critical"
    }


def calculate_gross_margin(
    db: Session,
    company_id: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> Dict[str, Any]:
    """
    Calculate Gross Margin.
    Formula: ((Revenue - COGS) / Revenue) * 100
    Industry target: 65-75%
    """
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    food_cost_data = calculate_food_cost_percent(db, company_id, start_date, end_date)
    gross_margin = 100 - food_cost_data["food_cost_percent"]
    
    return {
        "gross_margin_percent": round(gross_margin, 1),
        "revenue": food_cost_data["revenue"],
        "cogs": food_cost_data["cogs"],
        "gross_profit": food_cost_data["revenue"] - food_cost_data["cogs"],
        "status": "good" if gross_margin >= 65 else "warning" if gross_margin >= 55 else "critical"
    }


def get_cost_ratio_analysis(
    db: Session,
    company_id: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> Dict[str, Any]:
    """
    Get comprehensive cost ratio analysis.
    Breaks down all expense types as percentage of revenue.
    """
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    # Get total revenue
    revenue_result = db.execute(
        select(func.sum(Transaction.amount)).where(
            Transaction.company_id == company_id,
            Transaction.type == TransactionType.INCOME,
            Transaction.occurred_at >= start_date,
            Transaction.occurred_at < end_date + timedelta(days=1)
        )
    )
    revenue = float(revenue_result.scalar() or 0)
    
    # Get expenses by type
    expenses_by_type = {}
    for expense_type in ExpenseType:
        result = db.execute(
            select(func.sum(Transaction.amount)).where(
                Transaction.company_id == company_id,
                Transaction.type == TransactionType.EXPENSE,
                Transaction.expense_type == expense_type,
                Transaction.occurred_at >= start_date,
                Transaction.occurred_at < end_date + timedelta(days=1)
            )
        )
        amount = float(result.scalar() or 0)
        percent = (amount / revenue * 100) if revenue > 0 else 0
        expenses_by_type[expense_type.value] = {
            "amount": amount,
            "percent": round(percent, 1)
        }
    
    # Calculate total expense and net profit
    total_expense = sum(e["amount"] for e in expenses_by_type.values())
    net_profit = revenue - total_expense
    net_margin = (net_profit / revenue * 100) if revenue > 0 else 0
    
    return {
        "revenue": revenue,
        "total_expense": total_expense,
        "net_profit": net_profit,
        "net_margin_percent": round(net_margin, 1),
        "expenses_by_type": expenses_by_type,
        "prime_cost_percent": round(
            expenses_by_type.get("cogs", {}).get("percent", 0) + 
            expenses_by_type.get("labor", {}).get("percent", 0), 
            1
        )
    }


def calculate_break_even(
    db: Session,
    company_id: str
) -> Dict[str, Any]:
    """
    Calculate break-even point.
    Formula: Fixed Costs / Gross Margin Percent
    """
    # Get last 30 days data
    start_date = date.today() - timedelta(days=30)
    end_date = date.today()
    
    # Get fixed costs (Rent + Utility)
    fixed_costs = 0
    for expense_type in [ExpenseType.RENT, ExpenseType.UTILITY]:
        result = db.execute(
            select(func.sum(Transaction.amount)).where(
                Transaction.company_id == company_id,
                Transaction.type == TransactionType.EXPENSE,
                Transaction.expense_type == expense_type,
                Transaction.occurred_at >= start_date,
                Transaction.occurred_at < end_date + timedelta(days=1)
            )
        )
        fixed_costs += float(result.scalar() or 0)
    
    # Get gross margin
    margin_data = calculate_gross_margin(db, company_id, start_date, end_date)
    gross_margin_decimal = margin_data["gross_margin_percent"] / 100
    
    # Break-even point
    break_even_revenue = fixed_costs / gross_margin_decimal if gross_margin_decimal > 0 else 0
    
    # Current revenue
    current_revenue = margin_data["revenue"]
    
    return {
        "break_even_revenue": round(break_even_revenue, 2),
        "fixed_costs_monthly": fixed_costs,
        "gross_margin_percent": margin_data["gross_margin_percent"],
        "current_revenue": current_revenue,
        "above_break_even": current_revenue > break_even_revenue,
        "buffer_percent": round(((current_revenue - break_even_revenue) / break_even_revenue * 100) if break_even_revenue > 0 else 0, 1)
    }


def menu_engineering_classification(
    db: Session,
    company_id: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> List[Dict[str, Any]]:
    """
    Classify menu items using Menu Engineering Matrix.
    
    Star: High popularity, High profitability
    Plowhorse: High popularity, Low profitability  
    Puzzle: Low popularity, High profitability
    Dog: Low popularity, Low profitability
    
    Based on BCG Matrix adapted for restaurants.
    """
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    # Get all menus with their sales
    menus_result = db.execute(
        select(Menu).where(
            Menu.company_id == company_id,
            Menu.is_active == True
        )
    )
    menus = menus_result.scalars().all()
    
    if not menus:
        return []
    
    # Get sales data for each menu
    menu_data = []
    for menu in menus:
        sales_result = db.execute(
            select(func.sum(MenuSale.quantity)).where(
                MenuSale.menu_id == menu.id,
                MenuSale.date >= start_date,
                MenuSale.date < end_date + timedelta(days=1)
            )
        )
        quantity_sold = int(sales_result.scalar() or 0)
        
        menu_data.append({
            "id": str(menu.id),
            "name": menu.name,
            "category": menu.category,
            "selling_price": float(menu.selling_price),
            "cost": float(menu.cost_per_unit),
            "margin": menu.margin,
            "margin_percent": menu.margin_percent,
            "quantity_sold": quantity_sold,
            "total_profit": menu.margin * quantity_sold
        })
    
    # Calculate medians for classification
    quantities = [m["quantity_sold"] for m in menu_data if m["quantity_sold"] > 0]
    margins = [m["margin_percent"] for m in menu_data]
    
    if not quantities or not margins:
        return menu_data
    
    median_quantity = sorted(quantities)[len(quantities) // 2] if quantities else 0
    median_margin = sorted(margins)[len(margins) // 2] if margins else 0
    
    # Classify each menu
    for menu in menu_data:
        high_popularity = menu["quantity_sold"] >= median_quantity
        high_margin = menu["margin_percent"] >= median_margin
        
        if high_popularity and high_margin:
            menu["classification"] = "star"
            menu["recommendation"] = "รักษาไว้และโปรโมทต่อ"
        elif high_popularity and not high_margin:
            menu["classification"] = "plowhorse"
            menu["recommendation"] = "พิจารณาขึ้นราคาหรือลดต้นทุน"
        elif not high_popularity and high_margin:
            menu["classification"] = "puzzle"
            menu["recommendation"] = "เพิ่มการโปรโมทหรือปรับตำแหน่งในเมนู"
        else:
            menu["classification"] = "dog"
            menu["recommendation"] = "พิจารณานำออกจากเมนู"
    
    return menu_data


def get_shift_analysis(
    db: Session,
    company_id: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> Dict[str, Any]:
    """
    Analyze sales performance by shift.
    Shift 1: Morning (6:00-14:00)
    Shift 2: Afternoon (14:00-20:00)
    Shift 3: Evening (20:00-close)
    """
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    shifts = {
        1: {"name": "เช้า", "revenue": 0, "quantity": 0},
        2: {"name": "บ่าย", "revenue": 0, "quantity": 0},
        3: {"name": "เย็น", "revenue": 0, "quantity": 0}
    }
    
    for shift_num in [1, 2, 3]:
        result = db.execute(
            select(
                func.sum(MenuSale.revenue),
                func.sum(MenuSale.quantity)
            ).where(
                MenuSale.company_id == company_id,
                MenuSale.shift == shift_num,
                MenuSale.date >= start_date,
                MenuSale.date < end_date + timedelta(days=1)
            )
        )
        row = result.first()
        if row:
            shifts[shift_num]["revenue"] = float(row[0] or 0)
            shifts[shift_num]["quantity"] = int(row[1] or 0)
    
    total_revenue = sum(s["revenue"] for s in shifts.values())
    
    for shift in shifts.values():
        shift["percent"] = round((shift["revenue"] / total_revenue * 100) if total_revenue > 0 else 0, 1)
    
    best_shift = max(shifts.items(), key=lambda x: x[1]["revenue"])[0]
    
    return {
        "shifts": shifts,
        "total_revenue": total_revenue,
        "best_shift": best_shift,
        "best_shift_name": shifts[best_shift]["name"]
    }


def get_delivery_analysis(
    db: Session,
    company_id: str,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> Dict[str, Any]:
    """
    Analyze delivery vs dine-in performance.
    Calculates net margin after platform fees.
    """
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()
    
    channels = {}
    
    # Get sales by channel
    result = db.execute(
        select(
            MenuSale.channel,
            func.sum(MenuSale.revenue),
            func.sum(MenuSale.quantity)
        ).where(
            MenuSale.company_id == company_id,
            MenuSale.date >= start_date,
            MenuSale.date < end_date + timedelta(days=1)
        ).group_by(MenuSale.channel)
    )
    
    for row in result.all():
        channel = row[0] or "unknown"
        channels[channel] = {
            "revenue": float(row[1] or 0),
            "quantity": int(row[2] or 0),
            # Estimated platform fee (can be configured)
            "platform_fee_percent": 30 if channel == "delivery" else 0
        }
    
    # Calculate net margin
    for channel, data in channels.items():
        fee = data["revenue"] * (data["platform_fee_percent"] / 100)
        data["net_revenue"] = data["revenue"] - fee
        data["fee_amount"] = fee
    
    return {
        "channels": channels,
        "total_revenue": sum(c["revenue"] for c in channels.values()),
        "total_net_revenue": sum(c["net_revenue"] for c in channels.values())
    }
