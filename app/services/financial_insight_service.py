
from datetime import datetime, date
from calendar import monthrange

import jdatetime

from sqlalchemy import select

from app.database.db import SessionLocal
from app.models.entities import Transaction, Category, Budget


def get_month_range(year, month):
    start = datetime(year, month, 1)

    if month == 12:
        end = datetime(year + 1, 1, 1)
    else:
        end = datetime(year, month + 1, 1)

    return start, end


def get_previous_month(year, month):
    if month == 1:
        return year - 1, 12

    return year, month - 1


def percentage_change(current, previous):
    if previous == 0:
        return 0 if current == 0 else None

    return round(((current - previous) / previous) * 100, 1)


def calculate_savings_rate(income, expense):
    if income <= 0:
        return 0

    return round(((income - expense) / income) * 100, 1)


def normalize_datetime(value):
    if isinstance(value, datetime):
        return value

    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())

    raise TypeError("تاریخ باید از نوع date یا datetime باشد.")


def get_period_transactions(
    db,
    year=None,
    month=None,
    start_date=None,
    end_date=None,
):
    if start_date is None or end_date is None:
        if year is None or month is None:
            raise ValueError("بازه زمانی معتبر نیست.")

        start_date, end_date = get_month_range(year, month)

    start_date = normalize_datetime(start_date)
    end_date = normalize_datetime(end_date)

    return db.execute(
        select(Transaction, Category)
        .outerjoin(
            Category,
            Transaction.category_id == Category.id,
        )
        .where(
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date < end_date,
        )
        .order_by(Transaction.transaction_date)
    ).all()


def get_jalali_day(transaction_date):
    if isinstance(transaction_date, datetime):
        transaction_date = transaction_date.date()

    return jdatetime.date.fromgregorian(
        date=transaction_date
    ).day


def analyze_period(rows):
    income = 0
    expense = 0

    categories = {}
    daily_expenses = {}
    transactions = []

    for transaction, category in rows:
        amount = transaction.amount

        transactions.append({
            "id": transaction.id,
            "title": transaction.title,
            "amount": amount,
            "type": transaction.transaction_type,
            "date": transaction.transaction_date,
            "category": category.name if category else "بدون دسته‌بندی",
        })

        if transaction.transaction_type == "income":
            income += amount

        elif transaction.transaction_type == "expense":
            expense += amount

            category_name = (
                category.name if category else "بدون دسته‌بندی"
            )

            categories[category_name] = (
                categories.get(category_name, 0) + amount
            )

            day = get_jalali_day(
                transaction.transaction_date
            )

            daily_expenses[day] = (
                daily_expenses.get(day, 0) + amount
            )

    category_breakdown = [
        {
            "name": name,
            "amount": amount,
            "percentage": round(
                amount / expense * 100,
                1,
            ) if expense else 0,
        }
        for name, amount in sorted(
            categories.items(),
            key=lambda item: item[1],
            reverse=True,
        )
    ]

    daily_breakdown = [
        {
            "day": day,
            "amount": amount,
        }
        for day, amount in sorted(daily_expenses.items())
    ]

    largest_expense = max(
        (
            item for item in transactions
            if item["type"] == "expense"
        ),
        key=lambda item: item["amount"],
        default=None,
    )

    return {
        "income": income,
        "expense": expense,
        "balance": income - expense,
        "savings_rate": calculate_savings_rate(
            income,
            expense,
        ),
        "transaction_count": len(transactions),
        "category_breakdown": category_breakdown,
        "daily_breakdown": daily_breakdown,
        "largest_expense": largest_expense,
        "transactions": transactions,
    }


def get_budget_analysis(
    db,
    year,
    month,
    start_date=None,
    end_date=None,
):
    if start_date is None or end_date is None:
        start_date, end_date = get_month_range(year, month)

    start_date = normalize_datetime(start_date)
    end_date = normalize_datetime(end_date)

    rows = db.execute(
        select(Budget, Category)
        .join(
            Category,
            Budget.category_id == Category.id,
        )
        .where(
            Budget.year == year,
            Budget.month == month,
        )
    ).all()

    result = []

    for budget, category in rows:
        expense_rows = db.execute(
            select(Transaction.amount)
            .where(
                Transaction.category_id == category.id,
                Transaction.transaction_type == "expense",
                Transaction.transaction_date >= start_date,
                Transaction.transaction_date < end_date,
            )
        ).scalars().all()

        spent = sum(expense_rows)

        percentage = round(
            spent / budget.amount_limit * 100,
            1,
        ) if budget.amount_limit else 0

        result.append({
            "category_name": category.name,
            "limit": budget.amount_limit,
            "spent": spent,
            "remaining": budget.amount_limit - spent,
            "percentage": percentage,
            "exceeded": spent > budget.amount_limit,
        })

    return result


def generate_insights(current, previous, budgets):
    insights = []

    current_expense = current["expense"]
    previous_expense = previous["expense"]

    current_income = current["income"]
    savings_rate = current["savings_rate"]

    if current["transaction_count"] == 0:
        insights.append({
            "type": "info",
            "title": "داده کافی وجود ندارد",
            "message": "برای این ماه هنوز تراکنشی ثبت نشده است",
        })

    else:
        if previous_expense > 0:
            change = percentage_change(
                current_expense,
                previous_expense,
            )

            if change is not None:
                if change >= 20:
                    insights.append({
                        "type": "warning",
                        "title": "افزایش هزینه‌ها",
                        "message": (
                            f"هزینه‌های این ماه نسبت به ماه قبل "
                            f"{change} درصد افزایش داشته‌اند."
                        ),
                    })

                elif change <= -20:
                    insights.append({
                        "type": "success",
                        "title": "کاهش هزینه‌ها",
                        "message": (
                            f"هزینه‌های این ماه نسبت به ماه قبل "
                            f"{abs(change)} درصد کاهش داشته‌اند."
                        ),
                    })

        if current_income > 0:
            if savings_rate >= 30:
                insights.append({
                    "type": "success",
                    "title": "عملکرد خوب در پس‌انداز",
                    "message": (
                        f"نرخ پس‌انداز شما {savings_rate} درصد است "
                        "این روند را حفظ کنید."
                    ),
                })

            elif savings_rate < 10:
                insights.append({
                    "type": "warning",
                    "title": "فرصت بهبود پس‌انداز",
                    "message": (
                        f"نرخ پس‌انداز شما {savings_rate} درصد است "
                        "بررسی هزینه‌های غیرضروری می‌تواند مفید باشد."
                    ),
                })

        if current["balance"] < 0:
            insights.append({
                "type": "danger",
                "title": "هشدار تراز منفی",
                "message": (
                    "هزینه‌های این ماه از درآمد بیشتر شده‌اند. "
                    "بهتر است هزینه‌های غیرضروری را بررسی کنید."
                ),
            })

        if current["category_breakdown"]:
            top = current["category_breakdown"][0]

            if top["percentage"] >= 40:
                insights.append({
                    "type": "info",
                    "title": "دسته‌بندی پرهزینه",
                    "message": (
                        f'{top["name"]} با سهم {top["percentage"]} درصد، '
                        "بیشترین بخش هزینه‌های شما را تشکیل می‌دهد."
                    ),
                })

    for budget in budgets:
        if budget["exceeded"]:
            insights.append({
                "type": "danger",
                "title": "عبور از سقف بودجه",
                "message": (
                    f'هزینه دسته‌بندی {budget["category_name"]} '
                    f'{budget["spent"] - budget["limit"]:,} تومان '
                    "از بودجه تعیین‌شده بیشتر شده است"
                ),
            })

        elif budget["percentage"] >= 80:
            insights.append({
                "type": "warning",
                "title": "نزدیک‌شدن به سقف بودجه",
                "message": (
                    f'مصرف بودجه {budget["category_name"]} '
                    f'{budget["percentage"]} درصد شده است'
                ),
            })

    if not insights:
        insights.append({
            "type": "success",
            "title": "وضعیت مالی متعادل",
            "message": (
                "در داده‌های فعلی نشانه هشداردهنده مهمی مشاهده نشد."
            ),
        })

    return insights


def get_financial_insights(
    year=None,
    month=None,
    start_date=None,
    end_date=None,
    previous_start_date=None,
    previous_end_date=None,
    budget_year=None,
    budget_month=None,
):
    now = datetime.now()

    if start_date is None or end_date is None:
        year = year or now.year
        month = month or now.month

        if not 1 <= month <= 12:
            raise ValueError("ماه نامعتبر است")

        start_date, end_date = get_month_range(year, month)

        previous_year, previous_month = get_previous_month(
            year,
            month,
        )

        previous_start_date, previous_end_date = get_month_range(
            previous_year,
            previous_month,
        )

        budget_year = year
        budget_month = month

    else:
        if previous_start_date is None or previous_end_date is None:
            raise ValueError(
                "بازه ماه قبل نیز باید مشخص شود."
            )

        start_date = normalize_datetime(start_date)
        end_date = normalize_datetime(end_date)

        previous_start_date = normalize_datetime(
            previous_start_date
        )
        previous_end_date = normalize_datetime(
            previous_end_date
        )

        budget_year = budget_year or start_date.year
        budget_month = budget_month or start_date.month

    with SessionLocal() as db:
        current_rows = get_period_transactions(
            db,
            start_date=start_date,
            end_date=end_date,
        )

        previous_rows = get_period_transactions(
            db,
            start_date=previous_start_date,
            end_date=previous_end_date,
        )

        current = analyze_period(current_rows)
        previous = analyze_period(previous_rows)

        budgets = get_budget_analysis(
            db,
            budget_year,
            budget_month,
            start_date=start_date,
            end_date=end_date,
        )

        insights = generate_insights(
            current,
            previous,
            budgets,
        )

        expense_change = percentage_change(
            current["expense"],
            previous["expense"],
        )

        income_change = percentage_change(
            current["income"],
            previous["income"],
        )

        return {
            "year": budget_year,
            "month": budget_month,
            "current": current,
            "previous": previous,
            "expense_change": expense_change,
            "income_change": income_change,
            "budgets": budgets,
            "insights": insights,
        }
