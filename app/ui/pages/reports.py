from __future__ import annotations

from datetime import date
from pathlib import Path
import customtkinter as ctk
from tkinter import filedialog, messagebox

import jdatetime

from app.services.report_service import get_report_data
from app.utils.report_utils import generate_excel_report, generate_pdf_report


MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]


def _jalali_to_gregorian(value: str) -> date:
    cleaned = value.strip().replace("-", "/").replace(".", "/")
    parts = cleaned.split("/")
    if len(parts) != 3:
        raise ValueError("تاریخ را با قالب سال/ماه/روز وارد کنید؛ مانند ۱۴۰۵/۰۱/۰۱.")

    normalized = cleaned.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    year, month, day = (int(part) for part in normalized.split("/"))
    return jdatetime.date(year, month, day).togregorian()


def _today_jalali():
    today = jdatetime.date.today()
    return today.strftime("%Y/%m/%d")


def _first_day_current_jalali_month():
    today = jdatetime.date.today()
    return f"{today.year}/{today.month:02d}/01"


class ReportsPage(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.pack(fill="both", expand=True)

        self.create_layout()

    def create_layout(self):
        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=("#CBD5E1", "#475569"),
        )
        self.scroll.pack(fill="both", expand=True, padx=28, pady=24)

        header = ctk.CTkFrame(self.scroll, fg_color="transparent")
        header.pack(fill="x", pady=(0, 22))

        ctk.CTkLabel(
            header,
            text="گزارش‌گیری مالی",
            font=("Vazirmatn", 24, "bold"),
            text_color=("gray15", "white"),
        ).pack(anchor="e")

        ctk.CTkLabel(
            header,
            text="گزارش‌های مالی خود را در قالب PDF و Excel دریافت کنید.",
            font=("Vazirmatn", 11),
            text_color=("gray45", "#94A3B8"),
        ).pack(anchor="e", pady=(5, 0))

        self.create_date_card()
        self.create_export_cards()

        self.status_label = ctk.CTkLabel(
            self.scroll,
            text="",
            font=("Vazirmatn", 11),
            text_color=("#0F766E", "#5EEAD4"),
            anchor="e",
        )
        self.status_label.pack(fill="x", pady=(18, 0))

    def create_card(self, parent):
        return ctk.CTkFrame(
            parent,
            corner_radius=18,
            fg_color=("white", "#182438"),
            border_width=1,
            border_color=("#E2E8F0", "#26364D"),
        )

    def create_date_card(self):
        card = self.create_card(self.scroll)
        card.pack(fill="x", pady=(0, 18), padx=2)

        ctk.CTkLabel(
            card,
            text="بازه زمانی گزارش",
            font=("Vazirmatn", 15, "bold"),
            text_color=("gray15", "white"),
        ).pack(anchor="e", padx=20, pady=(18, 12))

        fields = ctk.CTkFrame(card, fg_color="transparent")
        fields.pack(fill="x", padx=20, pady=(0, 18))
        fields.grid_columnconfigure((0, 1), weight=1)

        start_frame = ctk.CTkFrame(fields, fg_color="transparent")
        start_frame.grid(row=0, column=1, sticky="ew", padx=(8, 0))

        end_frame = ctk.CTkFrame(fields, fg_color="transparent")
        end_frame.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        ctk.CTkLabel(
            start_frame,
            text="از تاریخ (شمسی)",
            font=("Vazirmatn", 10),
            text_color=("gray40", "#94A3B8"),
        ).pack(anchor="e", pady=(0, 6))

        ctk.CTkLabel(
            end_frame,
            text="تا تاریخ (شمسی)",
            font=("Vazirmatn", 10),
            text_color=("gray40", "#94A3B8"),
        ).pack(anchor="e", pady=(0, 6))

        self.start_entry = ctk.CTkEntry(
            start_frame,
            height=42,
            justify="right",
            font=("Vazirmatn", 12),
            placeholder_text="۱۴۰۵/۰۱/۰۱",
        )
        self.start_entry.pack(fill="x")
        self.start_entry.insert(0, _first_day_current_jalali_month())

        self.end_entry = ctk.CTkEntry(
            end_frame,
            height=42,
            justify="right",
            font=("Vazirmatn", 12),
            placeholder_text="۱۴۰۵/۰۱/۳۱",
        )
        self.end_entry.pack(fill="x")
        self.end_entry.insert(0, _today_jalali())

        ctk.CTkLabel(
            card,
            text="تاریخ‌ها را به‌شکل سال/ماه/روز وارد کنید. برای مثال: ۱۴۰۵/۰۱/۰۱",
            font=("Vazirmatn", 9),
            text_color=("gray50", "#64748B"),
        ).pack(anchor="e", padx=20, pady=(0, 15))

    def create_export_cards(self):
        container = ctk.CTkFrame(self.scroll, fg_color="transparent")
        container.pack(fill="x")
        container.grid_columnconfigure((0, 1), weight=1)

        self.create_export_card(
            container,
            column=1,
            title="گزارش PDF",
            description="گزارش فارسی و مناسب چاپ شامل خلاصه مالی، تراکنش‌ها، دسته‌بندی‌ها و بودجه‌ها.",
            icon="📄",
            button_text="دریافت فایل PDF",
            command=self.export_pdf,
        )

        self.create_export_card(
            container,
            column=0,
            title="گزارش Excel",
            description="فایل صفحه‌گسترده چندبرگی با امکان فیلتر، مرتب‌سازی و بررسی جزئیات.",
            icon="📊",
            button_text="دریافت فایل Excel",
            command=self.export_excel,
        )

    def create_export_card(self, parent, column, title, description, icon, button_text, command):
        card = self.create_card(parent)
        card.grid(row=0, column=column, sticky="nsew", padx=6, pady=2)

        ctk.CTkLabel(
            card,
            text=icon,
            font=("Segoe UI Emoji", 30),
        ).pack(anchor="e", padx=18, pady=(18, 6))

        ctk.CTkLabel(
            card,
            text=title,
            font=("Vazirmatn", 15, "bold"),
            text_color=("gray15", "white"),
        ).pack(anchor="e", padx=18)

        ctk.CTkLabel(
            card,
            text=description,
            font=("Vazirmatn", 10),
            text_color=("gray45", "#94A3B8"),
            justify="right",
            wraplength=310,
        ).pack(fill="x", padx=18, pady=(8, 18))

        ctk.CTkButton(
            card,
            text=button_text,
            command=command,
            height=42,
            corner_radius=11,
            font=("Vazirmatn", 11, "bold"),
            fg_color="#0D9488",
            hover_color="#0F766E",
        ).pack(fill="x", padx=18, pady=(0, 18))

    def get_selected_data(self):
        start = _jalali_to_gregorian(self.start_entry.get())
        end = _jalali_to_gregorian(self.end_entry.get())

        if start > end:
            raise ValueError("تاریخ شروع باید قبل از تاریخ پایان باشد.")

        return get_report_data(start, end)

    def export_pdf(self):
        try:
            data = self.get_selected_data()
            if not data["transactions"]:
                answer = messagebox.askyesno(
                    "گزارش خالی",
                    "در بازه انتخاب‌شده تراکنشی وجود ندارد. فایل گزارش خالی ساخته شود؟",
                    parent=self,
                )
                if not answer:
                    return

            path = filedialog.asksaveasfilename(
                parent=self,
                title="ذخیره گزارش PDF",
                defaultextension=".pdf",
                filetypes=[("PDF", "*.pdf")],
                initialfile="moneymind-report.pdf",
            )
            if not path:
                return

            generate_pdf_report(data, path)
            self.show_success(f"گزارش PDF با موفقیت ذخیره شد: {Path(path).name}")

        except Exception as error:
            messagebox.showerror("خطا در ساخت PDF", str(error), parent=self)

    def export_excel(self):
        try:
            data = self.get_selected_data()
            path = filedialog.asksaveasfilename(
                parent=self,
                title="ذخیره گزارش Excel",
                defaultextension=".xlsx",
                filetypes=[("Excel", "*.xlsx")],
                initialfile="moneymind-report.xlsx",
            )
            if not path:
                return

            generate_excel_report(data, path)
            self.show_success(f"گزارش Excel با موفقیت ذخیره شد: {Path(path).name}")

        except Exception as error:
            messagebox.showerror("خطا در ساخت Excel", str(error), parent=self)

    def show_success(self, message):
        self.status_label.configure(text=message)
        messagebox.showinfo("گزارش آماده شد", message, parent=self)
