
from sqlalchemy import select, func, or_
import jdatetime
from datetime import datetime
from app.database.db import SessionLocal
from app.models.entities import Account, Category, Transaction


DEFAULT_CATEGORIES = {
    "income": [
        ("حقوق", "💰", "#22C55E"),
        ("پروژه و فریلنسری", "💻", "#14B8A6"),
        ("سرمایه‌گذاری", "📈", "#6366F1"),
        ("هدیه", "🎁", "#EC4899"),
        ("سایر درآمدها", "➕", "#64748B"),
    ],
    "expense": [
        ("خوراک و مواد غذایی", "🛒", "#F59E0B"),
        ("حمل‌ونقل", "🚕", "#3B82F6"),
        ("خرید", "🛍️", "#EC4899"),
        ("قبوض و خدمات", "💡", "#8B5CF6"),
        ("سلامت و درمان", "🏥", "#EF4444"),
        ("تفریح", "🎮", "#14B8A6"),
        ("آموزش", "📚", "#06B6D4"),
        ("سایر هزینه‌ها", "➖", "#64748B"),
    ],
}


def get_dashboard_data():
    db = SessionLocal()

    try:
        now = datetime.now()

        month_start = now.replace(
            day=1,
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        )

        month_number = month_start.month - 5
        year = month_start.year

        while month_number <= 0:
            month_number += 12
            year -= 1

        six_months_ago = datetime(year, month_number, 1)

        accounts = db.scalars(
            select(Account).where(
                Account.is_active.is_(True)
            )
        ).all()

        account_ids = [account.id for account in accounts]

        initial_balance = sum(
            account.initial_balance for account in accounts
        )

        all_transactions = []
        transactions = []

        if account_ids:
            all_transactions = db.scalars(
                select(Transaction).where(
                    Transaction.account_id.in_(account_ids)
                )
            ).all()

            transactions = db.scalars(
                select(Transaction)
                .where(
                    Transaction.account_id.in_(account_ids),
                    Transaction.transaction_date >= six_months_ago,
                    Transaction.transaction_date <= now
                )
                .order_by(
                    Transaction.transaction_date.desc(),
                    Transaction.id.desc()
                )
            ).all()

        total_balance = initial_balance + sum(
            transaction.amount
            if transaction.transaction_type == "income"
            else -transaction.amount
            for transaction in all_transactions
        )

        current_income = 0
        current_expense = 0

        monthly_data = {}

        for i in range(6):
            month_number = six_months_ago.month + i
            month_year = six_months_ago.year

            while month_number > 12:
                month_number -= 12
                month_year += 1

            key = f"{month_year}-{month_number:02d}"

            month_date = datetime(month_year, month_number, 1)

            jalali_date = jdatetime.date.fromgregorian(
                date=month_date.date()
            )

            monthly_data[key] = {
                "label": jalali_date.strftime("%B"),
                "income": 0,
                "expense": 0
            }

        expense_categories = {}

        for transaction in transactions:
            amount = transaction.amount
            transaction_type = transaction.transaction_type
            transaction_date = transaction.transaction_date

            if transaction_date >= month_start:
                if transaction_type == "income":
                    current_income += amount

                elif transaction_type == "expense":
                    current_expense += amount

                    category_name = (
                        transaction.category.name
                        if transaction.category
                        else "بدون دسته‌بندی"
                    )

                    category_icon = (
                        transaction.category.icon
                        if transaction.category
                        else "📌"
                    )

                    category_color = (
                        transaction.category.color
                        if transaction.category
                        else "#64748B"
                    )

                    if category_name not in expense_categories:
                        expense_categories[category_name] = {
                            "name": category_name,
                            "amount": 0,
                            "icon": category_icon,
                            "color": category_color
                        }

                    expense_categories[category_name]["amount"] += amount

            key = (
                f"{transaction_date.year}-"
                f"{transaction_date.month:02d}"
            )

            if key in monthly_data:
                monthly_data[key][transaction_type] += amount

        savings = current_income - current_expense

        savings_rate = (
            (savings / current_income) * 100
            if current_income > 0 else 0
        )

        recent_transactions = []

        for transaction in transactions[:5]:
            jalali_date = jdatetime.datetime.fromgregorian(
                datetime=transaction.transaction_date
            )

            recent_transactions.append({
                "id": transaction.id,
                "title": transaction.title,
                "amount": transaction.amount,
                "type": transaction.transaction_type,
                "category": (
                    transaction.category.name
                    if transaction.category
                    else "بدون دسته‌بندی"
                ),
                "icon": (
                    transaction.category.icon
                    if transaction.category
                    else "📌"
                ),
                "date": jalali_date.strftime("%Y/%m/%d"),
                "account": transaction.account.name
            })

        return {
            "total_balance": total_balance,
            "income": current_income,
            "expense": current_expense,
            "savings": savings,
            "savings_rate": savings_rate,
            "monthly_chart": list(monthly_data.values()),
            "expense_categories": sorted(
                expense_categories.values(),
                key=lambda item: item["amount"],
                reverse=True
            ),
            "recent_transactions": recent_transactions
        }

    finally:
        db.close()


def seed_defaults():
    with SessionLocal() as session:
        if not session.scalar(select(Account.id).limit(1)):
            session.add(
                Account(
                    name="کیف پول نقدی",
                    account_type="cash",
                    initial_balance=0,
                    description="حساب پیش‌فرض"
                )
            )

        for kind, categories in DEFAULT_CATEGORIES.items():
            for name, icon, color in categories:
                exists = session.scalar(
                    select(Category.id).where(
                        Category.name == name,
                        Category.category_type == kind
                    )
                )

                if exists is None:
                    session.add(
                        Category(
                            name=name,
                            category_type=kind,
                            icon=icon,
                            color=color,
                            is_default=True
                        )
                    )

        session.commit()


def get_accounts():
    with SessionLocal() as session:
        return session.scalars(
            select(Account)
            .where(Account.is_active.is_(True))
            .order_by(Account.id)
        ).all()


def get_categories(transaction_type):
    with SessionLocal() as session:
        return session.scalars(
            select(Category)
            .where(Category.category_type == transaction_type)
            .order_by(Category.id)
        ).all()


def create_transaction(
    amount,
    transaction_type,
    title,
    description,
    transaction_date,
    account_id,
    category_id
):
    if amount <= 0:
        raise ValueError("مبلغ باید بیشتر از صفر باشد.")

    if transaction_type not in ("income", "expense"):
        raise ValueError("نوع تراکنش معتبر نیست.")

    if not title.strip():
        raise ValueError("عنوان تراکنش را وارد کنید.")

    with SessionLocal() as session:
        account = session.get(Account, account_id)

        if not account or not account.is_active:
            raise ValueError("حساب انتخاب‌شده معتبر نیست.")

        category = session.get(Category, category_id)

        if not category or category.category_type != transaction_type:
            raise ValueError("دسته‌بندی انتخاب‌شده معتبر نیست.")

        transaction = Transaction(
            amount=amount,
            transaction_type=transaction_type,
            title=title.strip(),
            description=description.strip() or None,
            transaction_date=transaction_date,
            account_id=account_id,
            category_id=category_id
        )

        session.add(transaction)
        session.commit()
        session.refresh(transaction)

        return transaction.id


def update_transaction(
    transaction_id,
    amount,
    transaction_type,
    title,
    description,
    transaction_date,
    account_id,
    category_id
):
    if amount <= 0:
        raise ValueError("مبلغ باید بیشتر از صفر باشد.")

    if transaction_type not in ("income", "expense"):
        raise ValueError("نوع تراکنش معتبر نیست.")

    if not title.strip():
        raise ValueError("عنوان تراکنش را وارد کنید.")

    with SessionLocal() as session:
        transaction = session.get(Transaction, transaction_id)

        if not transaction:
            raise ValueError("تراکنش پیدا نشد.")

        account = session.get(Account, account_id)
        category = session.get(Category, category_id)

        if not account or not account.is_active:
            raise ValueError("حساب انتخاب‌شده معتبر نیست.")

        if not category or category.category_type != transaction_type:
            raise ValueError("دسته‌بندی انتخاب‌شده معتبر نیست.")

        transaction.amount = amount
        transaction.transaction_type = transaction_type
        transaction.title = title.strip()
        transaction.description = description.strip() or None
        transaction.transaction_date = transaction_date
        transaction.account_id = account_id
        transaction.category_id = category_id

        session.commit()


def delete_transaction(transaction_id):
    with SessionLocal() as session:
        transaction = session.get(Transaction, transaction_id)

        if not transaction:
            raise ValueError("تراکنش پیدا نشد.")

        session.delete(transaction)
        session.commit()


def get_transactions(search=""):
    with SessionLocal() as session:
        query = (
            select(Transaction)
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        )

        if search.strip():
            term = f"%{search.strip()}%"
            query = (
                query.join(Account)
                .outerjoin(Category)
                .where(
                    or_(
                        Transaction.title.ilike(term),
                        Transaction.description.ilike(term),
                        Category.name.ilike(term),
                        Account.name.ilike(term)
                    )
                )
            )

        records = session.scalars(query).all()

        result = []

        for item in records:
            result.append({
                "id": item.id,
                "amount": item.amount,
                "type": item.transaction_type,
                "title": item.title,
                "description": item.description or "",
                "date": item.transaction_date,
                "account": item.account.name,
                "category": item.category.name if item.category else "بدون دسته‌بندی",
            })

        return result


def get_transaction(transaction_id):
    with SessionLocal() as session:
        item = session.get(Transaction, transaction_id)

        if not item:
            return None

        return {
            "id": item.id,
            "amount": item.amount,
            "type": item.transaction_type,
            "title": item.title,
            "description": item.description or "",
            "date": item.transaction_date,
            "account_id": item.account_id,
            "category_id": item.category_id,
        }


def get_transaction_summary():
    with SessionLocal() as session:
        income = session.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0))
            .where(Transaction.transaction_type == "income")
        ) or 0

        expense = session.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0))
            .where(Transaction.transaction_type == "expense")
        ) or 0

        return {
            "income": income,
            "expense": expense,
            "balance": income - expense,
        }


def get_account_overview(include_inactive=True):
    with SessionLocal() as session:
        query = select(Account).order_by(Account.id)

        if not include_inactive:
            query = query.where(Account.is_active.is_(True))

        accounts = session.scalars(query).all()

        transactions = session.scalars(
            select(Transaction).order_by(
                Transaction.transaction_date.desc(),
                Transaction.id.desc()
            )
        ).all()

        result = []

        for account in accounts:
            account_transactions = [
                item for item in transactions
                if item.account_id == account.id
            ]

            income = sum(
                item.amount
                for item in account_transactions
                if item.transaction_type == "income"
            )

            expense = sum(
                item.amount
                for item in account_transactions
                if item.transaction_type == "expense"
            )

            result.append({
                "id": account.id,
                "name": account.name,
                "type": account.account_type,
                "initial_balance": account.initial_balance,
                "income": income,
                "expense": expense,
                "balance": account.initial_balance + income - expense,
                "description": account.description or "",
                "is_active": account.is_active,
                "transaction_count": len(account_transactions),
                "last_transaction": (
                    account_transactions[0].transaction_date
                    if account_transactions else None
                )
            })

        return result


def create_account(name, account_type, initial_balance=0, description=""):
    allowed_types = {
        "cash",
        "bank",
        "card",
        "savings",
        "investment",
        "other"
    }

    name = name.strip()

    if not name:
        raise ValueError("نام حساب را وارد کنید.")

    if account_type not in allowed_types:
        raise ValueError("نوع حساب معتبر نیست.")

    if initial_balance < 0:
        raise ValueError("موجودی اولیه نمی‌تواند منفی باشد.")

    with SessionLocal() as session:
        exists = session.scalar(
            select(Account.id).where(
                func.lower(Account.name) == name.lower()
            )
        )

        if exists:
            raise ValueError("حسابی با این نام قبلاً ثبت شده است")

        account = Account(
            name=name,
            account_type=account_type,
            initial_balance=initial_balance,
            description=description.strip() or None,
            is_active=True
        )

        session.add(account)
        session.commit()

        return account.id


def update_account(
    account_id,
    name,
    account_type,
    initial_balance,
    description=""
):
    allowed_types = {
        "cash",
        "bank",
        "card",
        "savings",
        "investment",
        "other"
    }

    name = name.strip()

    if not name:
        raise ValueError("نام حساب را وارد کنید.")

    if account_type not in allowed_types:
        raise ValueError("نوع حساب معتبر نیست.")

    if initial_balance < 0:
        raise ValueError("موجودی اولیه نمی‌تواند منفی باشد.")

    with SessionLocal() as session:
        account = session.get(Account, account_id)

        if not account:
            raise ValueError("حساب پیدا نشد.")

        exists = session.scalar(
            select(Account.id).where(
                func.lower(Account.name) == name.lower(),
                Account.id != account_id
            )
        )

        if exists:
            raise ValueError("حساب دیگری با این نام وجود دارد.")

        account.name = name
        account.account_type = account_type
        account.initial_balance = initial_balance
        account.description = description.strip() or None

        session.commit()


def set_account_active(account_id, is_active):
    with SessionLocal() as session:
        account = session.get(Account, account_id)

        if not account:
            raise ValueError("حساب پیدا نشد.")

        if is_active:
            account.is_active = True
        else:
            account.is_active = False

        session.commit()


def get_account_summary():
    accounts = get_account_overview(include_inactive=True)

    active_accounts = [
        account for account in accounts
        if account["is_active"]
    ]

    return {
        "total_accounts": len(active_accounts),
        "total_balance": sum(
            account["balance"] for account in active_accounts
        ),
        "total_income": sum(
            account["income"] for account in active_accounts
        ),
        "total_expense": sum(
            account["expense"] for account in active_accounts
        )
    }
