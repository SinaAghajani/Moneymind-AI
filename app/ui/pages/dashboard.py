
import customtkinter as ctk

from app.ui.components.header import PageHeader
from app.ui.components.stat_card import StatCard
from app.ui.components.charts import FinanceCharts
from app.services.transaction_service import get_dashboard_data


def to_persian_digits(value):
    return str(value).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )


def format_toman(amount):
    formatted = f"{abs(int(amount)):,}"
    formatted = to_persian_digits(formatted)

    if amount < 0:
        return f"{formatted}- تومان"

    return f"{formatted} تومان"


class DashboardPage(ctk.CTkScrollableFrame):
    def __init__(self, master):
        super().__init__(
            master,
            fg_color="transparent",
            scrollbar_button_color=("#CBD5E1", "#334155")
        )

        self.pack(fill="both", expand=True, padx=28, pady=25)

        self.data = get_dashboard_data()

        self.create_header()
        self.create_stats()
        self.create_charts()
        self.create_transactions()

    def create_header(self):
        PageHeader(
            self,
            "داشبورد مالی",
            "خلاصه وضعیت مالی و عملکرد حساب‌های شما"
        )

    def create_stats(self):
        container = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        container.pack(fill="x", pady=(0, 20))

        for index in range(4):
            container.grid_columnconfigure(index, weight=1)

        income = self.data["income"]
        expense = self.data["expense"]
        savings = self.data["savings"]
        savings_rate = self.data["savings_rate"]

        savings_description = (
            f"نرخ پس‌انداز: {to_persian_digits(f'{savings_rate:.1f}')}٪"
        )

        cards = [
            (
                "موجودی کل",
                format_toman(self.data["total_balance"]),
                "موجودی تمام حساب‌های فعال",
                "◈",
                "#6366F1"
            ),
            (
                "درآمد این ماه",
                format_toman(income),
                "مجموع درآمدهای ماه جاری",
                "↗",
                "#22C55E"
            ),
            (
                "هزینه این ماه",
                format_toman(expense),
                "مجموع هزینه‌های ماه جاری",
                "↘",
                "#F97316"
            ),
            (
                "پس‌انداز این ماه",
                format_toman(savings),
                savings_description,
                "◎",
                "#14B8A6"
            )
        ]

        for index, data in enumerate(cards):
            card = StatCard(container, *data)
            card.grid(
                row=0,
                column=index,
                sticky="nsew",
                padx=6,
                pady=5
            )

    def create_charts(self):
        self.charts = FinanceCharts(self, self.data)
        self.charts.pack(fill="x", pady=(0, 22))

    def create_transactions(self):
        card = ctk.CTkFrame(
            self,
            corner_radius=18,
            fg_color=("white", "#182438")
        )
        card.pack(fill="x", pady=(0, 20))

        header = ctk.CTkFrame(
            card,
            fg_color="transparent"
        )
        header.pack(fill="x", padx=20, pady=18)

        ctk.CTkLabel(
            header,
            text="آخرین تراکنش‌ها",
            font=("Vazirmatn", 15, "bold")
        ).pack(side="right")

        ctk.CTkLabel(
            header,
            text="۵ تراکنش اخیر",
            font=("Vazirmatn", 10),
            text_color=("gray50", "#8493A8")
        ).pack(side="left")

        transactions = self.data.get("recent_transactions", [])

        if not transactions:
            ctk.CTkLabel(
                card,
                text="هنوز تراکنشی ثبت نکرده‌اید.",
                font=("Vazirmatn", 12),
                text_color=("gray50", "#94A3B8")
            ).pack(pady=(15, 30))
            return

        for index, transaction in enumerate(transactions):
            self.create_transaction_row(card, transaction)

            if index < len(transactions) - 1:
                ctk.CTkFrame(
                    card,
                    height=1,
                    fg_color=("#E2E8F0", "#26364C")
                ).pack(fill="x", padx=20, pady=3)

    def create_transaction_row(self, parent, transaction):
        row = ctk.CTkFrame(
            parent,
            fg_color="transparent"
        )
        row.pack(fill="x", padx=20, pady=9)

        is_income = transaction["type"] == "income"

        amount_color = "#22C55E" if is_income else "#F97316"
        sign = "+" if is_income else "-"

        amount_text = (
            f"{sign}{format_toman(transaction['amount'])}"
        )

        ctk.CTkLabel(
            row,
            text=amount_text,
            font=("Vazirmatn", 12, "bold"),
            text_color=amount_color
        ).pack(side="left")

        details = ctk.CTkFrame(
            row,
            fg_color="transparent"
        )
        details.pack(side="right", padx=12)

        ctk.CTkLabel(
            details,
            text=transaction["title"],
            font=("Vazirmatn", 12, "bold"),
            anchor="e"
        ).pack(anchor="e")

        subtitle = (
            f"{transaction['category']}  •  "
            f"{transaction['account']}  •  "
            f"{to_persian_digits(transaction['date'])}"
        )

        ctk.CTkLabel(
            details,
            text=subtitle,
            font=("Vazirmatn", 9),
            text_color=("gray50", "#8493A8"),
            anchor="e"
        ).pack(anchor="e")

        ctk.CTkLabel(
            row,
            text=transaction["icon"],
            font=("Segoe UI Emoji", 20),
            width=42,
            height=42,
            fg_color=("#F1F5F9", "#26364C"),
            corner_radius=12
        ).pack(side="right")
