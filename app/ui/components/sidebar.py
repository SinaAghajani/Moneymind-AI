
import customtkinter as ctk


class Sidebar(ctk.CTkFrame):
    def __init__(self, master, navigate):
        super().__init__(
            master,
            width=235,
            corner_radius=0,
            fg_color=("#E9EEF7", "#151F30")
        )

        self.navigate = navigate
        self.expanded = True
        self.expanded_width = 235
        self.collapsed_width = 72
        self.buttons = {}

        self.pack_propagate(False)

        self.items = [
            ("🏠", "داشبورد", "dashboard"),
            ("💳", "تراکنش‌ها", "transactions"),
            ("🏦", "حساب‌ها", "accounts"),
            ("🎯", "بودجه‌بندی", "budgets"),
            ("📊", "تحلیل مالی", "analytics"),
            ("📑", "گزارش‌ها", "reports"),
            ("🛡️", "پشتیبان‌گیری", "backup"),
            ("⚙️", "تنظیمات", "settings"),
        ]

        self.active_page = "dashboard"

        self.create_top()
        self.create_brand()
        self.create_navigation()
        self.create_footer()

    def create_top(self):
        self.top_frame = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        self.top_frame.pack(
            fill="x",
            padx=12,
            pady=(14, 5)
        )

        self.toggle_button = ctk.CTkButton(
            self.top_frame,
            text="☰",
            width=40,
            height=38,
            corner_radius=10,
            font=("Segoe UI", 19),
            fg_color="transparent",
            text_color=("#334155", "#CBD5E1"),
            hover_color=("#DCE5F2", "#26364C"),
            command=self.toggle
        )
        self.toggle_button.pack(side="left")

    def create_brand(self):
        self.brand = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        self.brand.pack(
            fill="x",
            padx=15,
            pady=(15, 30)
        )

        self.brand_icon = ctk.CTkLabel(
            self.brand,
            text="◈",
            font=("Segoe UI", 32, "bold"),
            text_color="#14B8A6"
        )
        self.brand_icon.pack(side="right", padx=(0, 8))

        self.brand_text = ctk.CTkFrame(
            self.brand,
            fg_color="transparent"
        )
        self.brand_text.pack(side="right")

        ctk.CTkLabel(
            self.brand_text,
            text="MoneyMind",
            font=("Segoe UI", 19, "bold"),
            anchor="e"
        ).pack(anchor="e")

        ctk.CTkLabel(
            self.brand_text,
            text="SMART FINANCE",
            font=("Segoe UI", 9),
            text_color=("gray45", "#8CA0B9")
        ).pack(anchor="e")

    def create_navigation(self):
        self.menu_title = ctk.CTkLabel(
            self,
            text="منوی اصلی",
            font=("Vazirmatn", 11),
            text_color=("gray45", "#8493A8"),
            anchor="e"
        )
        self.menu_title.pack(
            fill="x",
            padx=22,
            pady=(0, 12)
        )

        self.navigation_frame = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        self.navigation_frame.pack(
            fill="x",
            padx=9
        )

        for icon, title, page in self.items:
            button = ctk.CTkButton(
                self.navigation_frame,
                text=f"{icon}     {title}",
                height=46,
                corner_radius=12,
                anchor="e",
                font=("Vazirmatn", 13),
                fg_color="transparent",
                text_color=("gray20", "#CBD5E1"),
                hover_color=("#DCE5F2", "#26364C"),
                command=lambda p=page: self.navigate_to(p)
            )

            button.pack(
                fill="x",
                pady=3
            )

            self.buttons[page] = button

        self.set_active("dashboard")

    def create_footer(self):
        self.footer = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        self.footer.pack(
            side="bottom",
            fill="x",
            padx=14,
            pady=20
        )

        self.footer_line = ctk.CTkFrame(
            self.footer,
            height=1,
            fg_color=("#D5DEEB", "#29384C")
        )
        self.footer_line.pack(
            fill="x",
            pady=(0, 12)
        )

        self.developer_name = ctk.CTkLabel(
            self.footer,
            text="S.A",
            font=("Vazirmatn", 12, "bold"),
            text_color=("#0F766E", "#5EEAD4")
        )
        self.developer_name.pack(
            anchor="e",
            pady=(4, 0)
        )

        self.version_label = ctk.CTkLabel(
            self.footer,
            text="Version 1.1.8",
            font=("Segoe UI", 9),
            text_color=("gray55", "#718096")
        )
        self.version_label.pack(
            anchor="e",
            pady=(8, 0)
        )

    def navigate_to(self, page):
        self.set_active(page)
        self.navigate(page)

    def set_active(self, page):
        self.active_page = page

        for key, button in self.buttons.items():
            if key == page:
                button.configure(
                    fg_color=("#D5E5F5", "#243A52"),
                    text_color=("#0F766E", "#5EEAD4")
                )
            else:
                button.configure(
                    fg_color="transparent",
                    text_color=("gray20", "#CBD5E1")
                )

    def toggle(self):
        if self.expanded:
            self.collapse()
        else:
            self.expand()

    def collapse(self):
        self.expanded = False

        self.configure(width=self.collapsed_width)

        self.top_frame.pack_configure(padx=16)
        self.brand.pack_configure(
            padx=5,
            pady=(15, 25)
        )
        self.navigation_frame.pack_configure(padx=9)
        self.footer.pack_configure(
            padx=8,
            pady=15
        )

        self.brand_text.pack_forget()
        self.menu_title.pack_forget()

        for icon, title, page in self.items:
            self.buttons[page].configure(
                text=icon,
                anchor="center",
                font=("Segoe UI Emoji", 23),
                width=48
            )

        self.developer_label.pack_forget()

        self.developer_name.configure(text="SA")
        self.developer_name.pack(anchor="center")

        self.version_label.pack_forget()

        self.update_idletasks()
        self.master.update_idletasks()

    def expand(self):
        self.expanded = True

        self.configure(width=self.expanded_width)

        self.top_frame.pack_configure(padx=12)
        self.brand.pack_configure(
            padx=15,
            pady=(15, 30)
        )
        self.navigation_frame.pack_configure(padx=9)
        self.footer.pack_configure(
            padx=14,
            pady=20
        )

        self.brand_text.pack(side="right")

        self.menu_title.pack(
            fill="x",
            padx=22,
            pady=(0, 12)
        )

        for icon, title, page in self.items:
            self.buttons[page].configure(
                text=f"{icon}     {title}",
                anchor="e",
                font=("Vazirmatn", 13),
                width=0
            )

        self.developer_label.pack(anchor="e")

        self.developer_name.configure(
            text="سینا آقاجانی"
        )
        self.developer_name.pack(
            anchor="e",
            pady=(4, 0)
        )

        self.version_label.pack(
            anchor="e",
            pady=(8, 0)
        )

        self.update_idletasks()
        self.master.update_idletasks()
