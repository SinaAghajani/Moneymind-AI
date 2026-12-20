
import customtkinter as ctk

from config import APP_NAME, APP_VERSION, DEFAULT_THEME
from app.database.db import init_database
from app.services.transaction_service import seed_defaults

from app.ui.components.sidebar import Sidebar

from app.ui.pages.dashboard import DashboardPage
from app.ui.pages.settings import SettingsPage
from app.ui.pages.transactions import TransactionsPage
from app.ui.pages.accounts import AccountsPage
from app.ui.pages.budgets import BudgetsPage
from app.ui.pages.insights import InsightsPage
from app.ui.pages.reports import ReportsPage
from app.ui.pages.backup import BackupPage

class MoneyMindApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.current_page = "dashboard"
        self.current_page_widget = None

        ctk.set_appearance_mode(DEFAULT_THEME)
        ctk.set_default_color_theme("blue")

        self.title(f"{APP_NAME} | {APP_VERSION}")
        self.geometry("1440x900")
        self.minsize(1100, 700)

        self.configure(
            fg_color=("gray95", "#101827")
        )

        self.create_layout()
        self.show_page("dashboard")

    def create_layout(self):
        self.sidebar = Sidebar(
            self,
            navigate=self.show_page
        )

        self.sidebar.pack(
            side="right",
            fill="y"
        )

        self.content = ctk.CTkFrame(
            self,
            fg_color=("gray95", "#101827"),
            corner_radius=0
        )

        self.content.pack(
            side="left",
            fill="both",
            expand=True
        )

    def show_page(self, page):
        self.current_page = page

        for widget in self.content.winfo_children():
            widget.destroy()

        self.sidebar.set_active(page)

        if page == "dashboard":
            self.current_page_widget = DashboardPage(
                self.content
            )

        elif page == "transactions":
            self.current_page_widget = TransactionsPage(
                self.content,
                on_data_changed=self.on_transaction_changed
            )

        elif page == "accounts":
            self.current_page_widget = AccountsPage(
                self.content
            )

        elif page == "budgets":
            self.current_page_widget = BudgetsPage(
                self.content
            )

        elif page == "settings":
            self.current_page_widget = SettingsPage(
                self.content,
                change_theme=self.change_theme
            )

        elif page == "analytics":
            self.current_page_widget = InsightsPage(
                self.content
            )

        elif page == "reports":
            self.current_page_widget = ReportsPage(
                self.content
            )
        elif page == "backup":
            self.current_page_widget = BackupPage(self.content)    

        else:
            self.current_page_widget = None
            self.show_placeholder(page)

    def on_transaction_changed(self):
        if self.current_page == "dashboard":
            if self.current_page_widget:
                self.current_page_widget.refresh_data()

    def change_theme(self, theme):
        ctk.set_appearance_mode(theme)
        self.show_page(self.current_page)

    def show_placeholder(self, page):
        titles = {
            "accounts": "مدیریت حساب‌ها",
            "budgets": "بودجه‌بندی",
            "analytics": "تحلیل مالی",
            "reports": "گزارش‌های مالی"
        }

        title = titles.get(
            page,
            "صفحه جدید"
        )

        container = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )

        container.pack(
            fill="both",
            expand=True,
            padx=40,
            pady=40
        )

        ctk.CTkLabel(
            container,
            text=title,
            font=("Vazirmatn", 26, "bold")
        ).pack(anchor="e")

        ctk.CTkLabel(
            container,
            text="این بخش در مراحل بعدی توسعه داده خواهد شد.",
            font=("Vazirmatn", 13),
            text_color=("gray45", "#94A3B8")
        ).pack(
            anchor="e",
            pady=12
        )


def run():
    init_database()
    seed_defaults()

    app = MoneyMindApp()
    app.mainloop()
