
import customtkinter as ctk

from tkinter import filedialog, messagebox
from datetime import datetime
from pathlib import Path

from app.services.backup_service import (
    create_backup,
    get_backups,
    restore_backup
)


class BackupPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(
            parent,
            fg_color="transparent"
        )

        self.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=25
        )

        self.create_header()
        self.create_actions()
        self.create_history()

        self.refresh_backups()

    def create_header(self):
        header = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        header.pack(
            fill="x",
            pady=(0, 25)
        )

        ctk.CTkLabel(
            header,
            text="پشتیبان‌گیری و بازیابی",
            font=("Vazirmatn", 25, "bold"),
            anchor="e"
        ).pack(anchor="e")

        ctk.CTkLabel(
            header,
            text="مدیریت نسخه‌های پشتیبان اطلاعات مالی",
            font=("Vazirmatn", 12),
            text_color=("gray45", "#94A3B8"),
            anchor="e"
        ).pack(anchor="e", pady=(5, 0))

    def create_actions(self):
        actions = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        actions.pack(
            fill="x",
            pady=(0, 20)
        )

        self.backup_card = ctk.CTkFrame(
            actions,
            corner_radius=16,
            fg_color=("white", "#182438")
        )
        self.backup_card.pack(
            side="right",
            fill="both",
            expand=True,
            padx=(8, 0)
        )

        ctk.CTkLabel(
            self.backup_card,
            text="📦",
            font=("Segoe UI Emoji", 35)
        ).pack(
            anchor="e",
            padx=20,
            pady=(18, 5)
        )

        ctk.CTkLabel(
            self.backup_card,
            text="تهیه نسخه پشتیبان",
            font=("Vazirmatn", 16, "bold")
        ).pack(
            anchor="e",
            padx=20
        )

        ctk.CTkLabel(
            self.backup_card,
            text="ذخیره اطلاعات فعلی نرم‌افزار",
            font=("Vazirmatn", 11),
            text_color=("gray45", "#94A3B8")
        ).pack(
            anchor="e",
            padx=20,
            pady=(4, 15)
        )

        ctk.CTkButton(
            self.backup_card,
            text="تهیه پشتیبان",
            height=42,
            font=("Vazirmatn", 12),
            fg_color="#0D9488",
            hover_color="#0F766E",
            command=self.backup_now
        ).pack(
            fill="x",
            padx=20,
            pady=(0, 20)
        )

        self.restore_card = ctk.CTkFrame(
            actions,
            corner_radius=16,
            fg_color=("white", "#182438")
        )
        self.restore_card.pack(
            side="right",
            fill="both",
            expand=True,
            padx=(0, 8)
        )

        ctk.CTkLabel(
            self.restore_card,
            text="🔄",
            font=("Segoe UI Emoji", 35)
        ).pack(
            anchor="e",
            padx=20,
            pady=(18, 5)
        )

        ctk.CTkLabel(
            self.restore_card,
            text="بازیابی اطلاعات",
            font=("Vazirmatn", 16, "bold")
        ).pack(
            anchor="e",
            padx=20
        )

        ctk.CTkLabel(
            self.restore_card,
            text="بازگرداندن اطلاعات از نسخه پشتیبان",
            font=("Vazirmatn", 11),
            text_color=("gray45", "#94A3B8")
        ).pack(
            anchor="e",
            padx=20,
            pady=(4, 15)
        )

        ctk.CTkButton(
            self.restore_card,
            text="انتخاب فایل پشتیبان",
            height=42,
            font=("Vazirmatn", 12),
            fg_color="#475569",
            hover_color="#334155",
            command=self.restore_from_file
        ).pack(
            fill="x",
            padx=20,
            pady=(0, 20)
        )

    def create_history(self):
        self.history_card = ctk.CTkFrame(
            self,
            corner_radius=16,
            fg_color=("white", "#182438")
        )
        self.history_card.pack(
            fill="both",
            expand=True
        )

        header = ctk.CTkFrame(
            self.history_card,
            fg_color="transparent"
        )
        header.pack(
            fill="x",
            padx=20,
            pady=20
        )

        ctk.CTkButton(
            header,
            text="↻ بروزرسانی",
            width=115,
            height=34,
            font=("Vazirmatn", 10),
            fg_color=("gray85", "#26364C"),
            text_color=("gray20", "#CBD5E1"),
            hover_color=("gray80", "#34465E"),
            command=self.refresh_backups
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text="تاریخچه نسخه‌های پشتیبان",
            font=("Vazirmatn", 15, "bold")
        ).pack(side="right")

        self.backup_list = ctk.CTkScrollableFrame(
            self.history_card,
            fg_color="transparent"
        )
        self.backup_list.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=(0, 15)
        )

    def backup_now(self):
        try:
            path = create_backup()

            self.refresh_backups()

            messagebox.showinfo(
                "پشتیبان‌گیری موفق",
                f"نسخه پشتیبان با موفقیت ایجاد شد.\n\n{path}"
            )

        except Exception as error:
            messagebox.showerror(
                "خطا در پشتیبان‌گیری",
                str(error)
            )

    def restore_from_file(self):
        path = filedialog.askopenfilename(
            title="انتخاب نسخه پشتیبان",
            filetypes=[
                ("SQLite Database", "*.db"),
                ("All Files", "*.*")
            ]
        )

        if not path:
            return

        confirm = messagebox.askyesno(
            "تأیید بازیابی",
            "با بازیابی این نسخه، اطلاعات فعلی دیتابیس جایگزین می‌شوند.\n\n"
            "قبل از جایگزینی، یک نسخه اضطراری از اطلاعات فعلی ذخیره خواهد شد.\n\n"
            "آیا مطمئن هستید؟"
        )

        if not confirm:
            return

        try:
            result = restore_backup(path)

            messagebox.showinfo(
                "بازیابی موفق",
                "اطلاعات با موفقیت بازیابی شدند.\n\n"
                f"نسخه اضطراری اطلاعات قبلی:\n"
                f"{result['emergency_backup']}\n\n"
                "برای مشاهده اطلاعات جدید، صفحات نرم‌افزار را مجدداً باز کنید."
            )

            self.refresh_backups()

        except Exception as error:
            messagebox.showerror(
                "خطا در بازیابی",
                str(error)
            )

    def refresh_backups(self):
        for widget in self.backup_list.winfo_children():
            widget.destroy()

        try:
            backups = get_backups()
        except Exception as error:
            ctk.CTkLabel(
                self.backup_list,
                text=f"خطا در دریافت اطلاعات: {error}",
                font=("Vazirmatn", 12)
            ).pack(pady=20)
            return

        if not backups:
            ctk.CTkLabel(
                self.backup_list,
                text="هنوز نسخه پشتیبانی ایجاد نشده است.",
                font=("Vazirmatn", 12),
                text_color=("gray45", "#94A3B8")
            ).pack(pady=35)
            return

        for backup in backups:
            self.create_backup_row(backup)

    def create_backup_row(self, backup):
        row = ctk.CTkFrame(
            self.backup_list,
            corner_radius=12,
            fg_color=("gray96", "#202F43")
        )
        row.pack(
            fill="x",
            pady=5
        )

        size_mb = backup["size"] / (1024 * 1024)

        date_text = backup["modified"].strftime(
            "%Y/%m/%d - %H:%M"
        )

        ctk.CTkLabel(
            row,
            text="🗄️",
            font=("Segoe UI Emoji", 25)
        ).pack(
            side="right",
            padx=15,
            pady=12
        )

        info = ctk.CTkFrame(
            row,
            fg_color="transparent"
        )
        info.pack(
            side="right",
            fill="x",
            expand=True,
            pady=10
        )

        ctk.CTkLabel(
            info,
            text=backup["name"],
            font=("Segoe UI", 11, "bold"),
            anchor="e"
        ).pack(anchor="e")

        ctk.CTkLabel(
            info,
            text=f"{date_text}  |  {size_mb:.2f} MB",
            font=("Vazirmatn", 10),
            text_color=("gray45", "#94A3B8"),
            anchor="e"
        ).pack(anchor="e", pady=(4, 0))

        ctk.CTkButton(
            row,
            text="بازیابی",
            width=85,
            height=34,
            font=("Vazirmatn", 10),
            fg_color="#475569",
            hover_color="#334155",
            command=lambda p=backup["path"]: self.restore_from_selected(p)
        ).pack(
            side="left",
            padx=12
        )

    def restore_from_selected(self, path):
        if not messagebox.askyesno(
            "تأیید بازیابی",
            f"آیا می‌خواهید اطلاعات از این نسخه بازیابی شوند؟\n\n"
            f"{Path(path).name}\n\n"
            "از اطلاعات فعلی نیز نسخه اضطراری تهیه خواهد شد."
        ):
            return

        try:
            result = restore_backup(path)

            messagebox.showinfo(
                "بازیابی موفق",
                "اطلاعات با موفقیت بازیابی شدند.\n\n"
                f"نسخه اضطراری:\n{result['emergency_backup']}\n\n"
                "صفحات نرم‌افزار را مجدداً باز کنید."
            )

            self.refresh_backups()

        except Exception as error:
            messagebox.showerror(
                "خطا در بازیابی",
                str(error)
            )
