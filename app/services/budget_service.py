
from datetime import datetime
from calendar import monthrange

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from app.database.db import SessionLocal
from app.models.entities import Budget, Category, Transaction


def get_expense_categories():
    with SessionLocal() as db:
        categories = db.execute(
            select(Category)
            .where(Category.category_type == "expense")
            .order_by(Category.name)
        ).scalars().all()

        return [
            {
                "id": category.id,
                "name": category.name,
                "icon": category.icon or "📁",
                "color": category.color or "#0D9488",
            }
            for category in categories
        ]


def get_budget_overview(year, month):
    if not 1 <= month <= 12:
        raise ValueError("ماه نامعتبر است")

    start_date = datetime(year, month, 1)

    if month == 12:
        end_date = datetime(year + 1, 1, 1)
    else:
        end_date = datetime(year, month + 1, 1)

    with SessionLocal() as db:
        budgets = db.execute(
            select(Budget, Category)
            .join(Category, Budget.category_id == Category.id)
            .where(
                Budget.year == year,
                Budget.month == month,
            )
            .order_by(Category.name)
        ).all()

        result = []

        for budget, category in budgets:
            spent = db.execute(
                select(func.coalesce(func.sum(Transaction.amount), 0))
                .where(
                    Transaction.category_id == category.id,
                    Transaction.transaction_type == "expense",
                    Transaction.transaction_date >= start_date,
                    Transaction.transaction_date < end_date,
                )
            ).scalar_one()

            remaining = budget.amount_limit - spent

            percentage = (
                (spent / budget.amount_limit) * 100
                if budget.amount_limit > 0
                else 0
            )

            result.append({
                "id": budget.id,
                "category_id": category.id,
                "category_name": category.name,
                "icon": category.icon or "📁",
                "color": category.color or "#0D9488",
                "amount_limit": budget.amount_limit,
                "spent": spent,
                "remaining": remaining,
                "percentage": round(percentage, 1),
                "is_exceeded": spent > budget.amount_limit,
                "year": budget.year,
                "month": budget.month,
            })

        total_limit = sum(item["amount_limit"] for item in result)
        total_spent = sum(item["spent"] for item in result)

        return {
            "budgets": result,
            "total_limit": total_limit,
            "total_spent": total_spent,
            "total_remaining": total_limit - total_spent,
            "budget_count": len(result),
            "exceeded_count": sum(
                1 for item in result if item["is_exceeded"]
            ),
            "overall_percentage": round(
                total_spent / total_limit * 100, 1
            ) if total_limit else 0,
        }


def create_budget(category_id, amount_limit, year, month):
    if amount_limit <= 0:
        raise ValueError("مبلغ بودجه باید بیشتر از صفر باشد.")

    if not 1 <= month <= 12:
        raise ValueError("ماه نامعتبر است")

    with SessionLocal() as db:
        category = db.get(Category, category_id)

        if not category or category.category_type != "expense":
            raise ValueError("دسته‌بندی هزینه معتبر نیست.")

        existing = db.execute(
            select(Budget).where(
                Budget.category_id == category_id,
                Budget.year == year,
                Budget.month == month,
            )
        ).scalar_one_or_none()

        if existing:
            raise ValueError(
                "برای این دسته‌بندی در این ماه قبلاً بودجه ثبت شده است"
            )

        budget = Budget(
            category_id=category_id,
            amount_limit=amount_limit,
            year=year,
            month=month,
            title=f"بودجه {category.name}",
        )

        db.add(budget)

        try:
            db.commit()
            db.refresh(budget)
            return budget.id

        except IntegrityError:
            db.rollback()
            raise ValueError(
                "برای این دسته‌بندی در این ماه بودجه ثبت شده است"
            )


def update_budget(budget_id, category_id, amount_limit):
    if amount_limit <= 0:
        raise ValueError("مبلغ بودجه باید بیشتر از صفر باشد.")

    with SessionLocal() as db:
        budget = db.get(Budget, budget_id)

        if not budget:
            raise ValueError("بودجه موردنظر پیدا نشد.")

        category = db.get(Category, category_id)

        if not category or category.category_type != "expense":
            raise ValueError("دسته‌بندی هزینه معتبر نیست.")

        existing = db.execute(
            select(Budget).where(
                Budget.category_id == category_id,
                Budget.year == budget.year,
                Budget.month == budget.month,
                Budget.id != budget_id,
            )
        ).scalar_one_or_none()

        if existing:
            raise ValueError(
                "برای این دسته‌بندی در این ماه بودجه دیگری وجود دارد."
            )

        budget.category_id = category_id
        budget.amount_limit = amount_limit
        budget.title = f"بودجه {category.name}"

        db.commit()

        return True


def delete_budget(budget_id):
    with SessionLocal() as db:
        budget = db.get(Budget, budget_id)

        if not budget:
            raise ValueError("بودجه موردنظر پیدا نشد.")

        db.delete(budget)
        db.commit()

        return True


def get_budget_months():
    with SessionLocal() as db:
        months = db.execute(
            select(Budget.year, Budget.month)
            .distinct()
            .order_by(Budget.year.desc(), Budget.month.desc())
        ).all()

        return [
            {"year": year, "month": month}
            for year, month in months
        ]
