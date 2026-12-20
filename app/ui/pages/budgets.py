
import customtkinter as ctk
from tkinter import messagebox
import jdatetime

from datetime import datetime

from app.services.budget_service import (
    get_expense_categories,
    get_budget_overview,
    create_budget,
    update_budget,
    delete_budget,
)


FONT = "Vazirmatn"

COLORS = {
    "primary": "#0D9488",
    "primary_hover": "#0F766E",
    "background": ("gray95", "#101827"),
    "card": ("white", "#182438"),
    "border": ("gray85", "#29384D"),
    "text": ("#172033", "#F1F5F9"),
    "muted": ("#64748B", "#94A3B8"),
    "success": "#16A34A",
    "warning": "#D97706",
    "danger": "#DC2626",
}


MONTHS = [
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
]


def normalize_digits(value):
    value = str(value)

    for index, digit in enumerate("۰۱۲۳۴۵۶۷۸۹"):
        value = value.replace(digit, str(index))

    for index, digit in enumerate("٠١٢٣٤٥٦٧٨٩"):
        value = value.replace(digit, str(index))

    return value


def format_money(value):
    return f"{int(value):,} تومان"


def to_gregorian(jalali_year, jalali_month):
    return jdatetime.date(
        jalali_year,
        jalali_month,
        1,
    ).togregorian()


class BudgetDialog(ctk.CTkToplevel):

    def __init__(
        self,
        parent,
        year,
        month,
        on_save,
        budget=None,
        available_categories=None,
    ):
        super().__init__(parent)

        self.year = year
        self.month = month
        self.on_save = on_save
        self.budget = budget

        self.categories = (
            available_categories
            if available_categories is not None
            else get_expense_categories()
        )

        self.title(
            "ویرایش بودجه" if budget else "افزودن بودجه"
        )
        self.geometry("440x470")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["background"])

        self.transient(parent)
        self.grab_set()

        self.create_widgets()

        if budget:
            self.fill_data()

        self.after(100, self.focus_force)

    def create_widgets(self):

        container = ctk.CTkFrame(
            self,
            fg_color=COLORS["card"],
            corner_radius=18,
        )
        container.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=20,
        )

        ctk.CTkLabel(
            container,
            text="تنظیم بودجه ماهانه",
            font=(FONT, 21, "bold"),
            text_color=COLORS["text"],
        ).pack(
            anchor="e",
            padx=24,
            pady=(22, 8),
        )

        jalali_date = jdatetime.date.fromgregorian(
            date=datetime(self.year, self.month, 1).date()
        )

        ctk.CTkLabel(
            container,
            text=f"{MONTHS[jalali_date.month - 1]} {jalali_date.year}",
            font=(FONT, 12),
            text_color=COLORS["muted"],
        ).pack(
            anchor="e",
            padx=24,
            pady=(0, 15),
        )

        ctk.CTkLabel(
            container,
            text="دسته‌بندی هزینه",
            font=(FONT, 12, "bold"),
            text_color=COLORS["muted"],
        ).pack(
            anchor="e",
            padx=24,
            pady=(8, 6),
        )

        if self.categories:
            category_names = [
                item["name"] for item in self.categories
            ]

            initial_category = category_names[0]

            if self.budget:
                initial_category = self.budget["category_name"]

            self.category_var = ctk.StringVar(
                value=initial_category
            )

            self.category_menu = ctk.CTkOptionMenu(
                container,
                values=category_names,
                variable=self.category_var,
                font=(FONT, 12),
                dropdown_font=(FONT, 12),
                fg_color=COLORS["primary"],
                button_color=COLORS["primary_hover"],
                button_hover_color=COLORS["primary_hover"],
                height=42,
            )
            self.category_menu.pack(
                fill="x",
                padx=24,
            )

        else:
            self.category_var = ctk.StringVar(value="")

            ctk.CTkLabel(
                container,
                text="دسته‌بندی هزینه‌ای وجود ندارد.",
                font=(FONT, 11),
                text_color=COLORS["danger"],
            ).pack(
                anchor="e",
                padx=24,
            )

        ctk.CTkLabel(
            container,
            text="سقف بودجه (تومان)",
            font=(FONT, 12, "bold"),
            text_color=COLORS["muted"],
        ).pack(
            anchor="e",
            padx=24,
            pady=(18, 6),
        )

        self.amount_entry = ctk.CTkEntry(
            container,
            placeholder_text="مثلاً ۵۰۰۰۰۰۰",
            font=(FONT, 13),
            height=42,
            justify="right",
            border_color=COLORS["border"],
        )
        self.amount_entry.pack(
            fill="x",
            padx=24,
        )

        ctk.CTkLabel(
            container,
            text="بودجه فقط برای هزینه‌های همین دسته‌بندی محاسبه می‌شود.",
            font=(FONT, 10),
            text_color=COLORS["muted"],
            wraplength=350,
        ).pack(
            anchor="e",
            padx=24,
            pady=(12, 4),
        )

        buttons = ctk.CTkFrame(
            container,
            fg_color="transparent",
        )
        buttons.pack(
            fill="x",
            padx=24,
            pady=(25, 20),
        )

        ctk.CTkButton(
            buttons,
            text="ذخیره",
            font=(FONT, 12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            height=42,
            command=self.save,
        ).pack(
            side="right",
            expand=True,
            fill="x",
            padx=(5, 0),
        )

        ctk.CTkButton(
            buttons,
            text="انصراف",
            font=(FONT, 12),
            fg_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color=COLORS["border"],
            height=42,
            command=self.destroy,
        ).pack(
            side="left",
            expand=True,
            fill="x",
            padx=(0, 5),
        )

    def fill_data(self):

        self.category_var.set(
            self.budget["category_name"]
        )

        self.amount_entry.insert(
            0,
            str(self.budget["amount_limit"]),
        )

    def save(self):

        if not self.categories:
            messagebox.showwarning(
                "دسته‌بندی نامعتبر",
                "ابتدا یک دسته‌بندی هزینه ایجاد کنید.",
                parent=self,
            )
            return

        category_name = self.category_var.get()

        category = next(
            (
                item for item in self.categories
                if item["name"] == category_name
            ),
            None,
        )

        if not category:
            messagebox.showwarning(
                "خطا",
                "دسته‌بندی انتخاب‌شده معتبر نیست.",
                parent=self,
            )
            return

        amount_text = normalize_digits(
            self.amount_entry.get()
        )

        amount_text = (
            amount_text
            .replace(",", "")
            .replace("٬", "")
            .replace(" ", "")
        )

        try:
            amount = int(amount_text)

            if amount <= 0:
                raise ValueError

        except ValueError:
            messagebox.showwarning(
                "مبلغ نامعتبر",
                "سقف بودجه باید عددی صحیح و بزرگ‌تر از صفر باشد.",
                parent=self,
            )
            return

        try:
            if self.budget:
                update_budget(
                    budget_id=self.budget["id"],
                    category_id=category["id"],
                    amount_limit=amount,
                )
            else:
                create_budget(
                    category_id=category["id"],
                    amount_limit=amount,
                    year=self.year,
                    month=self.month,
                )

            self.on_save()
            self.destroy()

        except Exception as error:
            messagebox.showerror(
                "خطا",
                str(error),
                parent=self,
            )


class BudgetsPage:

    def __init__(self, parent):

        self.parent = parent

        today = jdatetime.date.fromgregorian(
            date=datetime.now().date()
        )

        self.year = today.year
        self.month = today.month

        self.frame = ctk.CTkFrame(
            parent,
            fg_color=COLORS["background"],
        )
        self.frame.pack(
            fill="both",
            expand=True,
        )

        self.create_layout()
        self.refresh()

    def create_layout(self):

        self.header = ctk.CTkFrame(
            self.frame,
            fg_color="transparent",
        )
        self.header.pack(
            fill="x",
            padx=28,
            pady=(24, 14),
        )

        title_frame = ctk.CTkFrame(
            self.header,
            fg_color="transparent",
        )
        title_frame.pack(side="right")

        ctk.CTkLabel(
            title_frame,
            text="مدیریت بودجه",
            font=(FONT, 23, "bold"),
            text_color=COLORS["text"],
        ).pack(anchor="e")

        ctk.CTkLabel(
            title_frame,
            text="برای هزینه‌های ماهانه خود برنامه‌ریزی کنید.",
            font=(FONT, 11),
            text_color=COLORS["muted"],
        ).pack(
            anchor="e",
            pady=(5, 0),
        )

        ctk.CTkButton(
            self.header,
            text="+ افزودن بودجه",
            font=(FONT, 12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            height=42,
            command=self.open_add_dialog,
        ).pack(side="left")

        self.month_frame = ctk.CTkFrame(
            self.frame,
            fg_color=COLORS["card"],
            corner_radius=14,
        )
        self.month_frame.pack(
            fill="x",
            padx=28,
            pady=(4, 12),
        )

        self.create_month_selector()

        self.summary_frame = ctk.CTkFrame(
            self.frame,
            fg_color="transparent",
        )
        self.summary_frame.pack(
            fill="x",
            padx=28,
            pady=8,
        )

        self.scroll = ctk.CTkScrollableFrame(
            self.frame,
            fg_color="transparent",
            scrollbar_button_color=COLORS["border"],
        )
        self.scroll.pack(
            fill="both",
            expand=True,
            padx=28,
            pady=(8, 20),
        )

    def create_month_selector(self):

        ctk.CTkButton(
            self.month_frame,
            text="ماه بعد ←",
            width=95,
            height=36,
            font=(FONT, 10),
            fg_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color=COLORS["border"],
            command=self.next_month,
        ).pack(
            side="left",
            padx=12,
            pady=12,
        )

        self.month_label = ctk.CTkLabel(
            self.month_frame,
            text="",
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"],
        )
        self.month_label.pack(
            side="left",
            expand=True,
        )

        ctk.CTkButton(
            self.month_frame,
            text="→ ماه قبل",
            width=95,
            height=36,
            font=(FONT, 10),
            fg_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color=COLORS["border"],
            command=self.previous_month,
        ).pack(
            side="right",
            padx=12,
            pady=12,
        )

        self.update_month_label()

    def update_month_label(self):

        self.month_label.configure(
            text=f"{MONTHS[self.month - 1]} {self.year}"
        )

    def previous_month(self):

        self.month -= 1

        if self.month < 1:
            self.month = 12
            self.year -= 1

        self.refresh()

    def next_month(self):

        self.month += 1

        if self.month > 12:
            self.month = 1
            self.year += 1

        self.refresh()

    def refresh(self):

        self.update_month_label()

        for widget in self.summary_frame.winfo_children():
            widget.destroy()

        for widget in self.scroll.winfo_children():
            widget.destroy()

        gregorian = to_gregorian(
            self.year,
            self.month,
        )

        try:
            self.data = get_budget_overview(
                gregorian.year,
                gregorian.month,
            )

        except Exception as error:
            messagebox.showerror(
                "خطا در دریافت بودجه‌ها",
                str(error),
                parent=self.frame,
            )
            return

        self.create_summary()
        self.create_budget_list()

    def create_summary(self):

        data = self.data

        items = [
            (
                "مجموع بودجه",
                format_money(data["total_limit"]),
                COLORS["text"],
            ),
            (
                "هزینه انجام‌شده",
                format_money(data["total_spent"]),
                COLORS["warning"],
            ),
            (
                "مانده بودجه",
                format_money(data["total_remaining"]),
                COLORS["success"]
                if data["total_remaining"] >= 0
                else COLORS["danger"],
            ),
        ]

        for title, value, color in items:

            card = ctk.CTkFrame(
                self.summary_frame,
                fg_color=COLORS["card"],
                corner_radius=14,
                border_width=1,
                border_color=COLORS["border"],
            )
            card.pack(
                side="right",
                fill="both",
                expand=True,
                padx=5,
            )

            ctk.CTkLabel(
                card,
                text=title,
                font=(FONT, 11),
                text_color=COLORS["muted"],
            ).pack(
                anchor="e",
                padx=14,
                pady=(14, 6),
            )

            ctk.CTkLabel(
                card,
                text=value,
                font=(FONT, 14, "bold"),
                text_color=color,
                wraplength=200,
            ).pack(
                anchor="e",
                padx=14,
                pady=(0, 14),
            )

        if data["exceeded_count"] > 0:

            warning = ctk.CTkFrame(
                self.summary_frame,
                fg_color=("#FEE2E2", "#3B2028"),
                corner_radius=12,
            )
            warning.pack(
                fill="x",
                pady=(10, 0),
            )

            ctk.CTkLabel(
                warning,
                text=(
                    f'⚠️ بودجه {data["exceeded_count"]} دسته‌بندی '
                    "از سقف تعیین‌شده عبور کرده است"
                ),
                font=(FONT, 11, "bold"),
                text_color=COLORS["danger"],
            ).pack(
                anchor="e",
                padx=16,
                pady=12,
            )

    def create_budget_list(self):

        budgets = self.data["budgets"]

        ctk.CTkLabel(
            self.scroll,
            text="بودجه‌های این ماه",
            font=(FONT, 16, "bold"),
            text_color=COLORS["text"],
        ).pack(
            anchor="e",
            pady=(10, 14),
        )

        if not budgets:
            self.create_empty_state()
            return

        for budget in budgets:
            self.create_budget_card(budget)

    def create_budget_card(self, budget):

        card = ctk.CTkFrame(
            self.scroll,
            fg_color=COLORS["card"],
            corner_radius=16,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(
            fill="x",
            pady=6,
        )

        content = ctk.CTkFrame(
            card,
            fg_color="transparent",
        )
        content.pack(
            fill="x",
            padx=18,
            pady=16,
        )

        header = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        header.pack(fill="x")

        title_frame = ctk.CTkFrame(
            header,
            fg_color="transparent",
        )
        title_frame.pack(side="right")

        ctk.CTkLabel(
            title_frame,
            text=f'{budget["icon"]}  {budget["category_name"]}',
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"],
        ).pack(anchor="e")

        percentage = budget["percentage"]

        if budget["is_exceeded"]:
            status = "عبور از بودجه"
            status_color = COLORS["danger"]

        elif percentage >= 80:
            status = "نزدیک به سقف بودجه"
            status_color = COLORS["warning"]

        else:
            status = "وضعیت مناسب"
            status_color = COLORS["success"]

        ctk.CTkLabel(
            header,
            text=status,
            font=(FONT, 10, "bold"),
            text_color=status_color,
        ).pack(side="left")

        details = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        details.pack(
            fill="x",
            pady=(16, 8),
        )

        ctk.CTkLabel(
            details,
            text=f'هزینه: {format_money(budget["spent"])}',
            font=(FONT, 11),
            text_color=COLORS["muted"],
        ).pack(side="right")

        ctk.CTkLabel(
            details,
            text=f'بودجه: {format_money(budget["amount_limit"])}',
            font=(FONT, 11),
            text_color=COLORS["muted"],
        ).pack(side="left")

        progress_value = min(
            max(percentage / 100, 0),
            1,
        )

        progress_color = (
            COLORS["danger"]
            if budget["is_exceeded"]
            else COLORS["warning"]
            if percentage >= 80
            else COLORS["primary"]
        )

        progress = ctk.CTkProgressBar(
            content,
            height=10,
            corner_radius=8,
            progress_color=progress_color,
            fg_color=COLORS["border"],
        )
        progress.pack(
            fill="x",
            pady=(4, 8),
        )
        progress.set(progress_value)

        bottom = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        bottom.pack(
            fill="x",
            pady=(2, 0),
        )

        remaining_text = (
            f'اضافه‌هزینه: {format_money(abs(budget["remaining"]))}'
            if budget["remaining"] < 0
            else f'باقی‌مانده: {format_money(budget["remaining"])}'
        )

        ctk.CTkLabel(
            bottom,
            text=remaining_text,
            font=(FONT, 10, "bold"),
            text_color=status_color,
        ).pack(side="right")

        ctk.CTkLabel(
            bottom,
            text=f"{percentage:.1f}٪ مصرف",
            font=(FONT, 10),
            text_color=COLORS["muted"],
        ).pack(side="left")

        actions = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        actions.pack(
            fill="x",
            pady=(12, 0),
        )

        ctk.CTkButton(
            actions,
            text="ویرایش",
            width=75,
            height=30,
            font=(FONT, 10),
            fg_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color=COLORS["border"],
            command=lambda b=budget: self.open_edit_dialog(b),
        ).pack(
            side="right",
            padx=3,
        )

        ctk.CTkButton(
            actions,
            text="حذف بودجه",
            width=90,
            height=30,
            font=(FONT, 10),
            fg_color=COLORS["danger"],
            hover_color="#B91C1C",
            command=lambda b=budget: self.remove_budget(b),
        ).pack(
            side="right",
            padx=3,
        )

    def create_empty_state(self):

        card = ctk.CTkFrame(
            self.scroll,
            fg_color=COLORS["card"],
            corner_radius=16,
        )
        card.pack(
            fill="x",
            pady=10,
        )

        ctk.CTkLabel(
            card,
            text="📊",
            font=(FONT, 32),
        ).pack(pady=(24, 8))

        ctk.CTkLabel(
            card,
            text="برای این ماه هنوز بودجه‌ای تعیین نکرده‌اید.",
            font=(FONT, 12, "bold"),
            text_color=COLORS["text"],
        ).pack(pady=(0, 6))

        ctk.CTkLabel(
            card,
            text="با تعیین سقف هزینه، مدیریت مالی بهتری داشته باشید.",
            font=(FONT, 10),
            text_color=COLORS["muted"],
        ).pack(pady=(0, 24))

    def open_add_dialog(self):

        gregorian = to_gregorian(
            self.year,
            self.month,
        )

        try:
            existing_categories = {
                item["category_id"]
                for item in self.data["budgets"]
            }

            categories = get_expense_categories()

            available = [
                item for item in categories
                if item["id"] not in existing_categories
            ]

            if not available:
                messagebox.showinfo(
                    "بودجه‌بندی",
                    "تمام دسته‌بندی‌های هزینه این ماه بودجه دارند.",
                    parent=self.frame,
                )
                return

            BudgetDialog(
                self.frame,
                year=gregorian.year,
                month=gregorian.month,
                on_save=self.refresh,
                available_categories=available,
            )

        except Exception as error:
            messagebox.showerror(
                "خطا",
                str(error),
                parent=self.frame,
            )

    def open_edit_dialog(self, budget):

        BudgetDialog(
            self.frame,
            year=budget["year"],
            month=budget["month"],
            on_save=self.refresh,
            budget=budget,
        )

    def remove_budget(self, budget):

        confirmed = messagebox.askyesno(
            "حذف بودجه",
            (
                f'آیا از حذف بودجه «{budget["category_name"]}» مطمئن هستید؟\n\n'
                "تراکنش‌های ثبت‌شده حذف نخواهند شد."
            ),
            parent=self.frame,
        )

        if not confirmed:
            return

        try:
            delete_budget(budget["id"])
            self.refresh()

        except Exception as error:
            messagebox.showerror(
                "خطا",
                str(error),
                parent=self.frame,
            )
