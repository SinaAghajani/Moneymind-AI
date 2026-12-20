import customtkinter as ctk
from tkinter import messagebox

from app.services.transaction_service import (
    get_account_overview,
    get_account_summary,
    create_account,
    update_account,
    set_account_active,
)
from app.utils.date_utils import gregorian_to_jalali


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
    "danger": "#DC2626",
    "warning": "#D97706",
}


ACCOUNT_TYPES = {
    "کیف پول نقدی": "cash",
    "حساب بانکی": "bank",
    "کارت بانکی": "card",
    "پس‌انداز": "savings",
    "سرمایه‌گذاری": "investment",
    "سایر": "other",
}

ACCOUNT_TYPE_LABELS = {
    value: key for key, value in ACCOUNT_TYPES.items()
}


def normalize_digits(value):
    value = str(value)

    persian = "۰۱۲۳۴۵۶۷۸۹"
    arabic = "٠١٢٣٤٥٦٧٨٩"

    for index, digit in enumerate(persian):
        value = value.replace(digit, str(index))

    for index, digit in enumerate(arabic):
        value = value.replace(digit, str(index))

    return value


def format_money(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = 0

    if number < 0:
        return f"-{abs(number):,} تومان"

    return f"{number:,} تومان"


def pick(mapping, *keys, default=0):
    """Return the first present key's value, otherwise default.

    Lets the UI tolerate different summary key names coming from the
    service layer without crashing on KeyError.
    """
    if not mapping:
        return default

    for key in keys:
        if key in mapping:
            return mapping[key]

    return default


class AccountDialog(ctk.CTkToplevel):

    def __init__(self, parent, on_save, account=None):
        super().__init__(parent)

        self.account = account
        self.on_save = on_save

        self.title("ویرایش حساب" if account else "افزودن حساب جدید")
        self.geometry("460x570")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["background"])

        self.transient(parent)
        self.grab_set()

        self.create_widgets()

        if account:
            self.fill_data()

        self.after(100, self.focus_force)

    def create_widgets(self):

        container = ctk.CTkFrame(
            self,
            fg_color=COLORS["card"],
            corner_radius=18,
        )
        container.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            container,
            text="اطلاعات حساب",
            font=(FONT, 21, "bold"),
            text_color=COLORS["text"],
        ).pack(anchor="e", padx=24, pady=(22, 18))

        self.name_entry = self.create_field(
            container,
            "نام حساب",
            "مثلاً حساب بانک ملی",
        )

        ctk.CTkLabel(
            container,
            text="نوع حساب",
            font=(FONT, 12, "bold"),
            text_color=COLORS["muted"],
        ).pack(anchor="e", padx=24, pady=(14, 6))

        self.type_var = ctk.StringVar(value="کیف پول نقدی")

        self.type_menu = ctk.CTkOptionMenu(
            container,
            values=list(ACCOUNT_TYPES.keys()),
            variable=self.type_var,
            font=(FONT, 12),
            dropdown_font=(FONT, 12),
            fg_color=COLORS["primary"],
            button_color=COLORS["primary_hover"],
            button_hover_color=COLORS["primary_hover"],
            height=40,
        )
        self.type_menu.pack(fill="x", padx=24)

        self.balance_entry = self.create_field(
            container,
            "موجودی اولیه (تومان)",
            "مثلاً ۵۰۰۰۰۰۰",
        )

        self.description_entry = self.create_field(
            container,
            "توضیحات",
            "توضیحات اختیاری حساب",
        )

        ctk.CTkLabel(
            container,
            text="موجودی اولیه مبنای محاسبه موجودی نهایی حساب است",
            font=(FONT, 10),
            text_color=COLORS["muted"],
            wraplength=380,
        ).pack(anchor="e", padx=24, pady=(10, 4))

        buttons = ctk.CTkFrame(
            container,
            fg_color="transparent",
        )
        buttons.pack(fill="x", padx=24, pady=(22, 20))

        ctk.CTkButton(
            buttons,
            text="ذخیره حساب",
            font=(FONT, 12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            height=42,
            command=self.save,
        ).pack(side="right", expand=True, fill="x", padx=(5, 0))

        ctk.CTkButton(
            buttons,
            text="انصراف",
            font=(FONT, 12),
            fg_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color=COLORS["border"],
            height=42,
            command=self.destroy,
        ).pack(side="left", expand=True, fill="x", padx=(0, 5))

    def create_field(self, parent, label, placeholder):

        ctk.CTkLabel(
            parent,
            text=label,
            font=(FONT, 12, "bold"),
            text_color=COLORS["muted"],
        ).pack(anchor="e", padx=24, pady=(12, 6))

        entry = ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            font=(FONT, 12),
            height=40,
            justify="right",
            border_color=COLORS["border"],
        )
        entry.pack(fill="x", padx=24)

        return entry

    def fill_data(self):

        self.name_entry.insert(0, self.account["name"])

        self.type_var.set(
            ACCOUNT_TYPE_LABELS.get(
                self.account["type"],
                "سایر",
            )
        )

        try:
            initial = int(self.account["initial_balance"])
        except (KeyError, TypeError, ValueError):
            initial = 0

        self.balance_entry.insert(0, f"{initial:,}")

        self.description_entry.insert(
            0,
            self.account.get("description") or "",
        )

    def save(self):

        name = self.name_entry.get().strip()
        account_type = ACCOUNT_TYPES[self.type_var.get()]

        balance_text = (
            normalize_digits(self.balance_entry.get())
            .replace(",", "")
            .replace("٬", "")
            .replace(" ", "")
            .strip()
        )

        description = self.description_entry.get().strip()

        if not name:
            messagebox.showwarning(
                "اطلاعات ناقص",
                "لطفاً نام حساب را وارد کنید.",
                parent=self,
            )
            return

        try:
            balance = int(balance_text or "0")

            if balance < 0:
                raise ValueError

        except ValueError:
            messagebox.showwarning(
                "موجودی نامعتبر",
                "موجودی اولیه باید یک عدد صحیح و غیرمنفی باشد.",
                parent=self,
            )
            return

        try:
            if self.account:
                update_account(
                    account_id=self.account["id"],
                    name=name,
                    account_type=account_type,
                    initial_balance=balance,
                    description=description,
                )
            else:
                create_account(
                    name=name,
                    account_type=account_type,
                    initial_balance=balance,
                    description=description,
                )

            self.on_save()
            self.destroy()

        except Exception as error:
            messagebox.showerror(
                "خطا",
                str(error),
                parent=self,
            )


class AccountsPage(ctk.CTkFrame):
    """Accounts management page.

    Subclasses CTkFrame so it behaves like the other pages and can be
    embedded directly into the main window's content frame.
    """

    def __init__(self, master, on_data_changed=None):
        super().__init__(master, fg_color=COLORS["background"])

        self.on_data_changed = on_data_changed

        self.pack(fill="both", expand=True)

        self.create_layout()
        self.refresh()

    def create_layout(self):

        self.header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        self.header.pack(fill="x", padx=28, pady=(24, 14))

        header_text = ctk.CTkFrame(
            self.header,
            fg_color="transparent",
        )
        header_text.pack(side="right")

        ctk.CTkLabel(
            header_text,
            text="مدیریت حساب‌ها",
            font=(FONT, 23, "bold"),
            text_color=COLORS["text"],
        ).pack(anchor="e")

        ctk.CTkLabel(
            header_text,
            text="حساب‌های مالی خود را مدیریت کنید.",
            font=(FONT, 11),
            text_color=COLORS["muted"],
        ).pack(anchor="e", pady=(5, 0))

        ctk.CTkButton(
            self.header,
            text="+ افزودن حساب",
            font=(FONT, 12, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            height=42,
            command=self.open_add_dialog,
        ).pack(side="left", padx=5)

        self.summary_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        self.summary_frame.pack(fill="x", padx=28, pady=8)

        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=COLORS["border"],
        )
        self.scroll.pack(
            fill="both",
            expand=True,
            padx=28,
            pady=(8, 24),
        )

    def refresh(self):

        for widget in self.summary_frame.winfo_children():
            widget.destroy()

        for widget in self.scroll.winfo_children():
            widget.destroy()

        summary = get_account_summary() or {}
        accounts = get_account_overview(include_inactive=True) or []

        self.create_summary(summary)

        active_accounts = [
            account for account in accounts
            if account.get("is_active")
        ]

        inactive_accounts = [
            account for account in accounts
            if not account.get("is_active")
        ]

        ctk.CTkLabel(
            self.scroll,
            text="حساب‌های فعال",
            font=(FONT, 16, "bold"),
            text_color=COLORS["text"],
        ).pack(anchor="e", pady=(12, 14))

        if active_accounts:
            for account in active_accounts:
                self.create_account_card(account, active=True)
        else:
            self.create_empty_state(
                "هنوز حساب فعالی ثبت نشده است"
            )

        if inactive_accounts:

            ctk.CTkLabel(
                self.scroll,
                text="حساب‌های غیرفعال",
                font=(FONT, 16, "bold"),
                text_color=COLORS["muted"],
            ).pack(anchor="e", pady=(24, 14))

            for account in inactive_accounts:
                self.create_account_card(account, active=False)

        if self.on_data_changed:
            self.on_data_changed()

    def create_summary(self, summary):

        account_count = pick(
            summary,
            "account_count",
            "accounts_count",
            "count",
            "total_accounts",
            default=0,
        )

        total_balance = pick(
            summary,
            "total_balance",
            "balance",
            default=0,
        )

        total_income = pick(
            summary,
            "total_income",
            "income",
            default=0,
        )

        total_expense = pick(
            summary,
            "total_expense",
            "expense",
            default=0,
        )

        items = [
            (
                "حساب‌های فعال",
                str(account_count),
                "تعداد حساب‌ها",
            ),
            (
                "مجموع موجودی",
                format_money(total_balance),
                "موجودی حساب‌های فعال",
            ),
            (
                "مجموع درآمد",
                format_money(total_income),
                "حساب‌های فعال",
            ),
            (
                "مجموع هزینه",
                format_money(total_expense),
                "حساب‌های فعال",
            ),
        ]

        for title, value, subtitle in items:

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
            ).pack(anchor="e", padx=14, pady=(14, 5))

            ctk.CTkLabel(
                card,
                text=value,
                font=(FONT, 15, "bold"),
                text_color=COLORS["text"],
                wraplength=190,
            ).pack(anchor="e", padx=14)

            ctk.CTkLabel(
                card,
                text=subtitle,
                font=(FONT, 9),
                text_color=COLORS["muted"],
            ).pack(anchor="e", padx=14, pady=(5, 14))

    def create_account_card(self, account, active=True):

        card = ctk.CTkFrame(
            self.scroll,
            fg_color=COLORS["card"],
            corner_radius=16,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", pady=6)

        content = ctk.CTkFrame(
            card,
            fg_color="transparent",
        )
        content.pack(fill="x", padx=18, pady=15)

        right = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        right.pack(side="right", fill="both", expand=True)

        name_row = ctk.CTkFrame(
            right,
            fg_color="transparent",
        )
        name_row.pack(anchor="e", fill="x")

        ctk.CTkLabel(
            name_row,
            text=account.get("name", "بدون نام"),
            font=(FONT, 15, "bold"),
            text_color=COLORS["text"],
        ).pack(side="right")

        type_label = ACCOUNT_TYPE_LABELS.get(
            account.get("type"),
            "سایر",
        )

        ctk.CTkLabel(
            right,
            text=type_label,
            font=(FONT, 10),
            text_color=COLORS["muted"],
        ).pack(anchor="e", pady=(5, 0))

        ctk.CTkLabel(
            right,
            text=f'تعداد تراکنش‌ها: {account.get("transaction_count", 0)}',
            font=(FONT, 10),
            text_color=COLORS["muted"],
        ).pack(anchor="e", pady=(5, 0))

        last_transaction = account.get("last_transaction")

        if last_transaction:
            try:
                last_date = gregorian_to_jalali(last_transaction)
            except Exception:
                last_date = "نامشخص"

            ctk.CTkLabel(
                right,
                text=f"آخرین تراکنش: {last_date}",
                font=(FONT, 9),
                text_color=COLORS["muted"],
            ).pack(anchor="e", pady=(4, 0))

        left = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        left.pack(side="left")

        balance = account.get("balance", 0)

        balance_color = (
            COLORS["success"]
            if balance >= 0
            else COLORS["danger"]
        )

        ctk.CTkLabel(
            left,
            text="موجودی فعلی",
            font=(FONT, 10),
            text_color=COLORS["muted"],
        ).pack(anchor="e")

        ctk.CTkLabel(
            left,
            text=format_money(balance),
            font=(FONT, 16, "bold"),
            text_color=balance_color,
        ).pack(anchor="e", pady=(4, 10))

        actions = ctk.CTkFrame(
            left,
            fg_color="transparent",
        )
        actions.pack(anchor="e")

        if active:

            ctk.CTkButton(
                actions,
                text="ویرایش",
                width=75,
                height=30,
                font=(FONT, 10),
                fg_color=COLORS["border"],
                text_color=COLORS["text"],
                hover_color=COLORS["border"],
                command=lambda a=account: self.open_edit_dialog(a),
            ).pack(side="right", padx=3)

            ctk.CTkButton(
                actions,
                text="غیرفعال‌سازی",
                width=95,
                height=30,
                font=(FONT, 10),
                fg_color=COLORS["danger"],
                hover_color="#B91C1C",
                command=lambda a=account: self.deactivate_account(a),
            ).pack(side="right", padx=3)

        else:

            ctk.CTkButton(
                actions,
                text="فعال‌سازی مجدد",
                width=125,
                height=30,
                font=(FONT, 10),
                fg_color=COLORS["primary"],
                hover_color=COLORS["primary_hover"],
                command=lambda a=account: self.activate_account(a),
            ).pack(side="right", padx=3)

    def create_empty_state(self, message):

        card = ctk.CTkFrame(
            self.scroll,
            fg_color=COLORS["card"],
            corner_radius=14,
        )
        card.pack(fill="x", pady=8)

        ctk.CTkLabel(
            card,
            text=message,
            font=(FONT, 12),
            text_color=COLORS["muted"],
        ).pack(pady=30)

    def open_add_dialog(self):

        AccountDialog(
            self,
            on_save=self.refresh,
        )

    def open_edit_dialog(self, account):

        AccountDialog(
            self,
            on_save=self.refresh,
            account=account,
        )

    def deactivate_account(self, account):

        confirmed = messagebox.askyesno(
            "غیرفعال‌سازی حساب",
            (
                f'آیا از غیرفعال‌سازی حساب «{account.get("name", "")}» مطمئن هستید؟\n\n'
                "سوابق تراکنش‌های این حساب حذف نمی‌شوند؛ "
                "اما حساب در ثبت تراکنش‌های جدید نمایش داده نخواهد شد."
            ),
            parent=self,
        )

        if not confirmed:
            return

        try:
            set_account_active(account["id"], False)
            self.refresh()

        except Exception as error:
            messagebox.showerror(
                "خطا",
                str(error),
                parent=self,
            )

    def activate_account(self, account):

        try:
            set_account_active(account["id"], True)
            self.refresh()

        except Exception as error:
            messagebox.showerror(
                "خطا",
                str(error),
                parent=self,
            )