import customtkinter as ctk


class SettingsPage(ctk.CTkFrame):
    def __init__(self, master, change_theme):
        super().__init__(master, fg_color="transparent")

        self.change_theme = change_theme

        self.pack(fill="both", expand=True, padx=35, pady=30)

        ctk.CTkLabel(
            self,
            text="تنظیمات برنامه",
            font=("Vazirmatn", 25, "bold")
        ).pack(anchor="e", pady=(0, 8))

        ctk.CTkLabel(
            self,
            text="شخصی‌سازی محیط و تنظیمات MoneyMind AI",
            font=("Vazirmatn", 12),
            text_color=("gray45", "#94A3B8")
        ).pack(anchor="e", pady=(0, 25))

        appearance = ctk.CTkFrame(
            self,
            corner_radius=16,
            fg_color=("white", "#182438")
        )
        appearance.pack(fill="x", pady=10)

        ctk.CTkLabel(
            appearance,
            text="ظاهر برنامه",
            font=("Vazirmatn", 15, "bold")
        ).pack(anchor="e", padx=22, pady=(20, 8))

        ctk.CTkLabel(
            appearance,
            text="حالت نمایش موردنظر خود را انتخاب کنید.",
            font=("Vazirmatn", 11),
            text_color=("gray50", "#94A3B8")
        ).pack(anchor="e", padx=22, pady=(0, 12))

        self.theme_selector = ctk.CTkSegmentedButton(
            appearance,
            values=["تاریک", "روشن"],
            font=("Vazirmatn", 12),
            command=self.on_theme_change
        )
        self.theme_selector.pack(anchor="e", padx=22, pady=(0, 22))

        self.theme_selector.set(
            "تاریک" if ctk.get_appearance_mode() == "Dark" else "روشن"
        )

        currency = ctk.CTkFrame(
            self,
            corner_radius=16,
            fg_color=("white", "#182438")
        )
        currency.pack(fill="x", pady=10)

        ctk.CTkLabel(
            currency,
            text="واحد پول",
            font=("Vazirmatn", 15, "bold")
        ).pack(anchor="e", padx=22, pady=(20, 5))

        ctk.CTkLabel(
            currency,
            text="تومان",
            font=("Vazirmatn", 13),
            text_color=("#0F766E", "#5EEAD4")
        ).pack(anchor="e", padx=22, pady=(0, 20))

        ai = ctk.CTkFrame(
            self,
            corner_radius=16,
            fg_color=("white", "#182438")
        )
        ai.pack(fill="x", pady=10)

        ctk.CTkLabel(
            ai,
            text="تحلیل هوشمند",
            font=("Vazirmatn", 15, "bold")
        ).pack(anchor="e", padx=22, pady=(20, 5))

        ctk.CTkLabel(
            ai,
            text="حالت آفلاین فعال است؛ اطلاعات مالی شما روی سیستم باقی می‌ماند.",
            font=("Vazirmatn", 11),
            text_color=("gray50", "#94A3B8")
        ).pack(anchor="e", padx=22, pady=(0, 20))

    def on_theme_change(self, value):
        self.change_theme("dark" if value == "تاریک" else "light")