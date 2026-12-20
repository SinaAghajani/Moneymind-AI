from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.database.db import SessionLocal
from app.models.entities import Account, Budget, Category, Transaction


def _as_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raise TypeError("تاریخ باید از نوع date یا datetime باشد.")


def _month_iterator(start: date, end: date):
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        yield year, month
        month += 1
        if month == 13:
            month = 1
            year += 1


def get_report_data(start_date, end_date):
    """
    آماده‌سازی تمام داده‌های گزارش در بازه انتخاب‌شده.

    تاریخ‌ها باید میلادی باشند. خروجی مستقل از رابط کاربری است و برای
    تولید PDF و Excel استفاده می‌شود.
    """
    start = _as_date(start_date)
    end = _as_date(end_date)

    if start > end:
        raise ValueError("تاریخ شروع نباید بعد از تاریخ پایان باشد.")

    start_dt = datetime.combine(start, datetime.min.time())
    end_exclusive = datetime.combine(end + timedelta(days=1), datetime.min.time())

    with SessionLocal() as session:
        transaction_rows = session.execute(
            select(Transaction, Account.name, Category.name)
            .join(Account, Transaction.account_id == Account.id)
            .outerjoin(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.transaction_date >= start_dt,
                Transaction.transaction_date < end_exclusive,
            )
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        ).all()

        transactions = []
        category_totals = defaultdict(lambda: {"income": 0, "expense": 0})
        account_totals = defaultdict(lambda: {"income": 0, "expense": 0})
        monthly_totals = defaultdict(lambda: {"income": 0, "expense": 0})

        total_income = 0
        total_expense = 0

        for item, account_name, category_name in transaction_rows:
            amount = float(item.amount or 0)
            kind = item.transaction_type
            if kind not in ("income", "expense"):
                continue

            tx_date = item.transaction_date
            if isinstance(tx_date, datetime):
                tx_day = tx_date.date()
            else:
                tx_day = tx_date

            category_label = category_name or "بدون دسته‌بندی"
            account_label = account_name or "حساب نامشخص"
            month_key = f"{tx_day.year:04d}-{tx_day.month:02d}"

            transactions.append({
                "id": item.id,
                "date": tx_day,
                "title": item.title or "",
                "description": item.description or "",
                "type": kind,
                "type_label": "درآمد" if kind == "income" else "هزینه",
                "amount": amount,
                "category": category_label,
                "account": account_label,
            })

            category_totals[category_label][kind] += amount
            account_totals[account_label][kind] += amount
            monthly_totals[month_key][kind] += amount

            if kind == "income":
                total_income += amount
            else:
                total_expense += amount

        categories = [
            {
                "category": name,
                "income": values["income"],
                "expense": values["expense"],
                "net": values["income"] - values["expense"],
            }
            for name, values in sorted(
                category_totals.items(),
                key=lambda pair: pair[1]["expense"] + pair[1]["income"],
                reverse=True,
            )
        ]

        accounts = [
            {
                "account": name,
                "income": values["income"],
                "expense": values["expense"],
                "net": values["income"] - values["expense"],
            }
            for name, values in sorted(account_totals.items())
        ]

        monthly = [
            {
                "month": month_key,
                "income": values["income"],
                "expense": values["expense"],
                "net": values["income"] - values["expense"],
            }
            for month_key, values in sorted(monthly_totals.items())
        ]

        budget_rows = []
        for year, month in _month_iterator(start, end):
            budgets = session.execute(
                select(Budget, Category.name)
                .join(Category, Budget.category_id == Category.id)
                .where(Budget.year == year, Budget.month == month)
                .order_by(Category.name)
            ).all()

            month_start = datetime(year, month, 1)
            if month == 12:
                next_month = datetime(year + 1, 1, 1)
            else:
                next_month = datetime(year, month + 1, 1)

            for budget, category_name in budgets:
                spent = session.scalar(
                    select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                        Transaction.transaction_type == "expense",
                        Transaction.category_id == budget.category_id,
                        Transaction.transaction_date >= month_start,
                        Transaction.transaction_date < next_month,
                    )
                ) or 0
                limit = float(budget.amount_limit or 0)
                spent = float(spent)
                budget_rows.append({
                    "year": year,
                    "month": month,
                    "category": category_name,
                    "limit": limit,
                    "spent": spent,
                    "remaining": limit - spent,
                    "usage_percent": (spent / limit * 100) if limit > 0 else 0,
                })

        return {
            "start_date": start,
            "end_date": end,
            "summary": {
                "income": total_income,
                "expense": total_expense,
                "balance": total_income - total_expense,
                "transaction_count": len(transactions),
                "income_count": sum(1 for item in transactions if item["type"] == "income"),
                "expense_count": sum(1 for item in transactions if item["type"] == "expense"),
            },
            "transactions": transactions,
            "categories": categories,
            "accounts": accounts,
            "monthly": monthly,
            "budgets": budget_rows,
        }
