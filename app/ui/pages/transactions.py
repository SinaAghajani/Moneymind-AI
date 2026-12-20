import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime

import jdatetime

from app.services import transaction_service as service
from app.utils.date_utils import (
    jalali_to_gregorian,
    gregorian_to_jalali,
    format_toman,
)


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


def parse_jalali_date(text):
    """Parse 'YYYY/MM/DD' (Persian or Latin digits) into a jdatetime.date."""

    normalized = (
        str(text)
        .strip()
        .translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
        .translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
        .replace("-", "/")
    )

    parts = normalized.split("/")

    if len(parts) != 3:
        raise ValueError("تاریخ باید به شکل ۱۴۰۵/۰۹/۲۸ باشد.")

    year, month, day = (int(part) for part in parts)

    return jdatetime.date(year, month, day)


def jalali_month_days(year, month):
    """Return the number of days in a Jalali month."""

    if month <= 6:
        return 31

    if month <= 11:
        return 30

    # Esfand: 30 days in leap years, 29 otherwise.
    return 30 if jdatetime.date(year, 1, 1).isleap() else 29


class TransactionDialog(ctk.CTkToplevel):

    def __init__(self, master, on_saved, transaction_id=None):
        super().__init__(master)

        self.on_saved = on_saved
        self.transaction_id = transaction_id
        self.accounts = service.get_accounts()
        self.categories = []
        self.category_map = {}
        self.account_map = {
            account.name: account.id for account in self.accounts
        }

        self.title("ثبت تراکنش" if not transaction_id else "ویرایش تراکنش")
        self.geometry("510x690")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        self.configure(fg_color=("gray96", "#101827"))

        self.create_form()

        if transaction_id:
            self.load_transaction()

        self.after(
            150,
            lambda: self.title_entry.focus_set()
            if self.winfo_exists() else None,
        )

    # --------------------------------------------------
    # Form
    # --------------------------------------------------

    def create_form(self):
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=28, pady=18)

        ctk.CTkLabel(
            container,
            text="ویرایش تراکنش" if self.transaction_id else "تراکنش جدید",
            font=("Vazirmatn", 23, "bold"),
        ).pack(anchor="e", pady=(0, 12))

        form = ctk.CTkScrollableFrame(
            container,
            fg_color="transparent",
            scrollbar_button_color="#64748B",
        )
        form.pack(fill="both", expand=True)

        self.type_var = ctk.StringVar(value="expense")

        ctk.CTkLabel(
            form,
            text="نوع تراکنش",
            font=("Vazirmatn", 12),
        ).pack(anchor="e", pady=(5, 6))

        self.type_menu = ctk.CTkSegmentedButton(
            form,
            values=["درآمد", "هزینه"],
            font=("Vazirmatn", 12),
            command=self.on_type_change,
        )
        self.type_menu.pack(fill="x", pady=(0, 12))
        self.type_menu.set("هزینه")

        self.title_entry = self.create_field(
            form, "عنوان تراکنش", "مثلاً خرید روزانه"
        )

        self.amount_entry = self.create_field(
            form, "مبلغ به تومان", "مثلاً 250000"
        )

        ctk.CTkLabel(
            form,
            text="دسته‌بندی",
            font=("Vazirmatn", 12),
        ).pack(anchor="e", pady=(5, 6))

        self.category_menu = ctk.CTkOptionMenu(
            form,
            values=["در حال بارگذاری"],
            font=("Vazirmatn", 12),
            dropdown_font=("Vazirmatn", 12),
            anchor="e",
            height=38,
        )
        self.category_menu.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            form,
            text="حساب",
            font=("Vazirmatn", 12),
        ).pack(anchor="e", pady=(5, 6))

        account_names = list(self.account_map.keys()) or ["حسابی وجود ندارد"]

        self.account_menu = ctk.CTkOptionMenu(
            form,
            values=account_names,
            font=("Vazirmatn", 12),
            dropdown_font=("Vazirmatn", 12),
            anchor="e",
            height=38,
        )
        self.account_menu.pack(fill="x", pady=(0, 12))

        self.date_entry = self.create_field(
            form,
            "تاریخ شمسی",
            "۱۴۰۵/۰۹/۲۸",
        )

        today = jdatetime.date.today()

        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, today.strftime("%Y/%m/%d"))

        self.date_entry.bind("<Button-1>", self.open_jalali_calendar)

        ctk.CTkLabel(
            form,
            text="توضیحات",
            font=("Vazirmatn", 12),
        ).pack(anchor="e", pady=(5, 6))

        self.description_entry = ctk.CTkTextbox(
            form,
            height=75,
            corner_radius=10,
            font=("Vazirmatn", 12),
        )
        self.description_entry.pack(fill="x", pady=(0, 12))

        self.save_button = ctk.CTkButton(
            container,
            text="ذخیره تراکنش",
            height=46,
            corner_radius=12,
            font=("Vazirmatn", 13, "bold"),
            fg_color="#0D9488",
            hover_color="#0F766E",
            command=self.save,
        )
        self.save_button.pack(fill="x", pady=(12, 0))

        self.on_type_change("هزینه")

    def create_field(self, master, label, placeholder):
        ctk.CTkLabel(
            master,
            text=label,
            font=("Vazirmatn", 12),
        ).pack(anchor="e", pady=(5, 6))

        entry = ctk.CTkEntry(
            master,
            placeholder_text=placeholder,
            height=38,
            corner_radius=10,
            font=("Vazirmatn", 12),
            justify="right",
        )
        entry.pack(fill="x", pady=(0, 12))

        return entry

    # --------------------------------------------------
    # Jalali date picker
    # --------------------------------------------------

    def open_jalali_calendar(self, event=None):
        today = jdatetime.date.today()

        try:
            current = parse_jalali_date(self.date_entry.get())
        except (ValueError, TypeError):
            current = today

        popup = ctk.CTkToplevel(self)
        popup.title("انتخاب تاریخ")
        popup.geometry("340x300")
        popup.resizable(False, False)
        popup.transient(self.winfo_toplevel())
        popup.grab_set()

        popup.update_idletasks()

        x = self.date_entry.winfo_rootx()
        y = (
            self.date_entry.winfo_rooty()
            + self.date_entry.winfo_height()
            + 5
        )

        popup.geometry(f"+{x}+{y}")

        year_var = ctk.StringVar(value=str(current.year))
        month_var = ctk.StringVar(value=MONTHS[current.month - 1])
        day_var = ctk.StringVar(value=str(current.day))

        years = [
            str(year)
            for year in range(today.year - 10, today.year + 11)
        ]

        def get_days():
            year = int(year_var.get())
            month = MONTHS.index(month_var.get()) + 1

            return [
                str(day)
                for day in range(1, jalali_month_days(year, month) + 1)
            ]

        def update_days(*args):
            days = get_days()
            day_menu.configure(values=days)

            if day_var.get() not in days:
                day_var.set(days[-1])

        title = ctk.CTkLabel(
            popup,
            text="انتخاب تاریخ شمسی",
            font=("Vazirmatn", 17, "bold"),
        )
        title.pack(pady=(20, 15))

        selectors = ctk.CTkFrame(
            popup,
            fg_color="transparent",
        )
        selectors.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(selectors, text="سال").grid(
            row=0, column=0, padx=5
        )
        ctk.CTkLabel(selectors, text="ماه").grid(
            row=0, column=1, padx=5
        )
        ctk.CTkLabel(selectors, text="روز").grid(
            row=0, column=2, padx=5
        )

        year_menu = ctk.CTkOptionMenu(
            selectors,
            variable=year_var,
            values=years,
            width=85,
            command=update_days,
        )
        year_menu.grid(row=1, column=0, padx=5, pady=8)

        month_menu = ctk.CTkOptionMenu(
            selectors,
            variable=month_var,
            values=MONTHS,
            width=105,
            command=update_days,
        )
        month_menu.grid(row=1, column=1, padx=5, pady=8)

        day_menu = ctk.CTkOptionMenu(
            selectors,
            variable=day_var,
            values=get_days(),
            width=75,
        )
        day_menu.grid(row=1, column=2, padx=5, pady=8)

        def select_today():
            year_var.set(str(today.year))
            month_var.set(MONTHS[today.month - 1])
            update_days()
            day_var.set(str(today.day))

        def confirm():
            selected_date = (
                f"{int(year_var.get()):04d}/"
                f"{MONTHS.index(month_var.get()) + 1:02d}/"
                f"{int(day_var.get()):02d}"
            )

            self.date_entry.delete(0, "end")
            self.date_entry.insert(0, selected_date)

            popup.destroy()

        ctk.CTkButton(
            popup,
            text="امروز",
            fg_color="#334155",
            hover_color="#475569",
            command=select_today,
        ).pack(fill="x", padx=25, pady=(15, 5))

        ctk.CTkButton(
            popup,
            text="تأیید تاریخ",
            command=confirm,
        ).pack(fill="x", padx=25, pady=5)

    # --------------------------------------------------
    # Type switching
    # --------------------------------------------------

    def on_type_change(self, value):
        kind = "income" if value == "درآمد" else "expense"
        self.type_var.set(kind)

        categories = service.get_categories(kind)

        self.categories = categories
        self.category_map = {
            category.name: category.id for category in categories
        }

        names = list(self.category_map.keys())

        self.category_menu.configure(
            values=names or ["دسته‌بندی موجود نیست"]
        )

        if names:
            self.category_menu.set(names[0])

    # --------------------------------------------------
    # Load for edit
    # --------------------------------------------------

    def load_transaction(self):
        item = service.get_transaction(self.transaction_id)

        if not item:
            messagebox.showerror("خطا", "تراکنش پیدا نشد.", parent=self)
            self.destroy()
            return

        self.title_entry.insert(0, item["title"])
        self.amount_entry.insert(0, str(item["amount"]))

        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, gregorian_to_jalali(item["date"]))

        self.description_entry.insert("1.0", item["description"])

        self.type_menu.set(
            "درآمد" if item["type"] == "income" else "هزینه"
        )

        self.on_type_change(self.type_menu.get())

        for name, category_id in self.category_map.items():
            if category_id == item["category_id"]:
                self.category_menu.set(name)
                break

        for name, account_id in self.account_map.items():
            if account_id == item["account_id"]:
                self.account_menu.set(name)
                break

    # --------------------------------------------------
    # Save
    # --------------------------------------------------

    def save(self):
        try:
            title = self.title_entry.get().strip()

            amount_text = (
                self.amount_entry.get()
                .strip()
                .replace(",", "")
                .replace("٬", "")
                .translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
                .translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
            )

            try:
                amount = int(amount_text)
            except ValueError:
                raise ValueError("مبلغ را به‌صورت عدد وارد کنید.")

            transaction_type = self.type_var.get()

            try:
                jalali_date = parse_jalali_date(self.date_entry.get())
            except ValueError as error:
                raise ValueError(
                    str(error) or "تاریخ واردشده معتبر نیست."
                )

            transaction_date = jalali_to_gregorian(
                f"{jalali_date.year:04d}/"
                f"{jalali_date.month:02d}/"
                f"{jalali_date.day:02d}"
            )

            account_name = self.account_menu.get()
            category_name = self.category_menu.get()

            if account_name not in self.account_map:
                raise ValueError("لطفاً یک حساب معتبر انتخاب کنید.")

            if category_name not in self.category_map:
                raise ValueError("لطفاً یک دسته‌بندی معتبر انتخاب کنید.")

            account_id = self.account_map[account_name]
            category_id = self.category_map[category_name]

            description = self.description_entry.get(
                "1.0", "end"
            ).strip()

            if not title:
                raise ValueError("عنوان تراکنش را وارد کنید.")

            if amount <= 0:
                raise ValueError("مبلغ باید بیشتر از صفر باشد.")

            if self.transaction_id:
                service.update_transaction(
                    self.transaction_id,
                    amount,
                    transaction_type,
                    title,
                    description,
                    transaction_date,
                    account_id,
                    category_id,
                )
            else:
                service.create_transaction(
                    amount,
                    transaction_type,
                    title,
                    description,
                    transaction_date,
                    account_id,
                    category_id,
                )

            self.on_saved()
            self.destroy()

        except (ValueError, KeyError) as error:
            messagebox.showwarning(
                "بررسی اطلاعات",
                str(error) or "اطلاعات واردشده معتبر نیست.",
                parent=self,
            )

        except Exception as error:
            messagebox.showerror(
                "خطای ذخیره‌سازی",
                f"ذخیره تراکنش انجام نشد:\n{error}",
                parent=self,
            )


class TransactionsPage(ctk.CTkFrame):

    def __init__(self, master, on_data_changed=None):
        self.on_data_changed = on_data_changed
        super().__init__(master, fg_color="transparent")

        self.pack(fill="both", expand=True, padx=28, pady=25)

        self.search_var = ctk.StringVar()

        self.create_header()
        self.create_summary()
        self.create_toolbar()
        self.create_table()

        self.refresh()

        if self.on_data_changed:
            self.on_data_changed()

    def create_header(self):
        ctk.CTkLabel(
            self,
            text="مدیریت تراکنش‌ها",
            font=("Vazirmatn", 25, "bold"),
        ).pack(anchor="e")

        ctk.CTkLabel(
            self,
            text="تمام درآمدها و هزینه‌های ثبت‌شده خود را مدیریت کنید.",
            font=("Vazirmatn", 12),
            text_color=("gray45", "#94A3B8"),
        ).pack(anchor="e", pady=(5, 20))

    def create_summary(self):
        self.summary_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        self.summary_frame.pack(fill="x", pady=(0, 18))

        for index in range(3):
            self.summary_frame.grid_columnconfigure(index, weight=1)

        self.summary_labels = {}

        items = [
            ("income", "مجموع درآمد", "#22C55E"),
            ("expense", "مجموع هزینه", "#F97316"),
            ("balance", "خالص تراکنش‌ها", "#14B8A6"),
        ]

        for index, (key, title, color) in enumerate(items):
            card = ctk.CTkFrame(
                self.summary_frame,
                corner_radius=14,
                fg_color=("white", "#182438"),
            )
            card.grid(
                row=0,
                column=index,
                sticky="ew",
                padx=5,
            )

            ctk.CTkLabel(
                card,
                text=title,
                font=("Vazirmatn", 11),
                text_color=("gray45", "#94A3B8"),
            ).pack(anchor="e", padx=16, pady=(13, 5))

            value = ctk.CTkLabel(
                card,
                text="۰ تومان",
                font=("Vazirmatn", 16, "bold"),
                text_color=color,
            )
            value.pack(anchor="e", padx=16, pady=(0, 14))

            self.summary_labels[key] = value

    def create_toolbar(self):
        toolbar = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        toolbar.pack(fill="x", pady=(0, 15))

        ctk.CTkButton(
            toolbar,
            text="+ ثبت تراکنش جدید",
            width=165,
            height=40,
            corner_radius=10,
            font=("Vazirmatn", 12, "bold"),
            fg_color="#0D9488",
            hover_color="#0F766E",
            command=self.open_add_dialog,
        ).pack(side="right")

        self.search_entry = ctk.CTkEntry(
            toolbar,
            textvariable=self.search_var,
            placeholder_text="جست‌وجوی عنوان، دسته‌بندی یا حساب...",
            height=40,
            width=300,
            font=("Vazirmatn", 11),
            justify="right",
        )
        self.search_entry.pack(side="left", padx=5)

        self.search_entry.bind(
            "<Return>",
            lambda event: self.refresh(),
        )

        ctk.CTkButton(
            toolbar,
            text="جست‌وجو",
            width=85,
            height=40,
            font=("Vazirmatn", 11),
            command=self.refresh,
        ).pack(side="left", padx=5)

    def create_table(self):
        self.table = ctk.CTkScrollableFrame(
            self,
            corner_radius=15,
            fg_color=("white", "#182438"),
        )
        self.table.pack(fill="both", expand=True)

    def open_add_dialog(self):
        if not service.get_accounts():
            messagebox.showwarning(
                "حساب موجود نیست",
                "برای ثبت تراکنش ابتدا باید یک حساب ایجاد کنید.",
                parent=self,
            )
            return

        TransactionDialog(self, self.refresh)

    def open_edit_dialog(self, transaction_id):
        TransactionDialog(
            self,
            self.refresh,
            transaction_id=transaction_id,
        )

    def delete(self, transaction_id, title):
        confirmed = messagebox.askyesno(
            "حذف تراکنش",
            f"آیا از حذف تراکنش «{title}» مطمئن هستید؟",
            parent=self,
        )

        if not confirmed:
            return

        try:
            service.delete_transaction(transaction_id)
            self.refresh()

        except Exception as error:
            messagebox.showerror(
                "خطا",
                str(error),
                parent=self,
            )

    def refresh(self):
        summary = service.get_transaction_summary()

        for key in ["income", "expense", "balance"]:
            value = summary[key]
            self.summary_labels[key].configure(
                text=format_toman(value)
            )

        for widget in self.table.winfo_children():
            widget.destroy()

        headers = ["عنوان و دسته‌بندی", "تاریخ", "حساب", "مبلغ", "عملیات"]

        for index, title in enumerate(headers):
            self.table.grid_columnconfigure(index, weight=1)

            ctk.CTkLabel(
                self.table,
                text=title,
                font=("Vazirmatn", 11, "bold"),
                text_color=("gray45", "#94A3B8"),
            ).grid(
                row=0,
                column=index,
                sticky="ew",
                padx=8,
                pady=15,
            )

        records = service.get_transactions(self.search_var.get())

        if not records:
            ctk.CTkLabel(
                self.table,
                text="هنوز تراکنشی ثبت نشده است",
                font=("Vazirmatn", 14),
                text_color=("gray50", "#94A3B8"),
            ).grid(
                row=1,
                column=0,
                columnspan=5,
                pady=65,
            )
            return

        for row_index, item in enumerate(records, start=1):
            title_frame = ctk.CTkFrame(
                self.table,
                fg_color="transparent",
            )
            title_frame.grid(
                row=row_index,
                column=0,
                sticky="ew",
                padx=8,
                pady=10,
            )

            ctk.CTkLabel(
                title_frame,
                text=item["title"],
                font=("Vazirmatn", 11, "bold"),
                anchor="e",
            ).pack(anchor="e")

            ctk.CTkLabel(
                title_frame,
                text=item["category"],
                font=("Vazirmatn", 9),
                text_color=("gray50", "#94A3B8"),
                anchor="e",
            ).pack(anchor="e")

            date = gregorian_to_jalali(item["date"])

            ctk.CTkLabel(
                self.table,
                text=date,
                font=("Vazirmatn", 10),
            ).grid(
                row=row_index,
                column=1,
                padx=5,
                pady=10,
            )

            ctk.CTkLabel(
                self.table,
                text=item["account"],
                font=("Vazirmatn", 10),
            ).grid(
                row=row_index,
                column=2,
                padx=5,
                pady=10,
            )

            is_income = item["type"] == "income"

            amount_text = (
                f"+ {format_toman(item['amount'])}"
                if is_income
                else f"- {format_toman(item['amount'])}"
            )

            ctk.CTkLabel(
                self.table,
                text=amount_text,
                font=("Vazirmatn", 10, "bold"),
                text_color="#22C55E" if is_income else "#F97316",
            ).grid(
                row=row_index,
                column=3,
                padx=5,
                pady=10,
            )

            actions = ctk.CTkFrame(
                self.table,
                fg_color="transparent",
            )
            actions.grid(
                row=row_index,
                column=4,
                padx=5,
                pady=7,
            )

            ctk.CTkButton(
                actions,
                text="ویرایش",
                width=55,
                height=28,
                font=("Vazirmatn", 9),
                fg_color="#2563EB",
                hover_color="#1D4ED8",
                command=lambda item_id=item["id"]: self.open_edit_dialog(item_id),
            ).pack(side="right", padx=2)

            ctk.CTkButton(
                actions,
                text="حذف",
                width=48,
                height=28,
                font=("Vazirmatn", 9),
                fg_color="#DC2626",
                hover_color="#B91C1C",
                command=lambda item_id=item["id"], title=item["title"]: self.delete(
                    item_id, title
                ),
            ).pack(side="right", padx=2)