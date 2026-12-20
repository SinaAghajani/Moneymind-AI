import customtkinter as ctk


class StatCard(ctk.CTkFrame):
    def __init__(self, master, title, value, subtitle, icon, color, **kwargs):
        super().__init__(
            master,
            corner_radius=18,
            border_width=1,
            border_color=("gray85", "#273449"),
            fg_color=("white", "#182438"),
            **kwargs
        )

        self.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=18, pady=(17, 8))

        ctk.CTkLabel(
            top,
            text=title,
            font=("Vazirmatn", 13),
            text_color=("gray40", "#A7B3C5")
        ).pack(side="right")

        ctk.CTkLabel(
            top,
            text=icon,
            font=("Segoe UI Emoji", 22),
            text_color=color
        ).pack(side="left")

        ctk.CTkLabel(
            self,
            text=value,
            font=("Vazirmatn", 23, "bold"),
            text_color=("gray10", "#F1F5F9"),
            anchor="e"
        ).pack(fill="x", padx=18, pady=5)

        ctk.CTkLabel(
            self,
            text=subtitle,
            font=("Vazirmatn", 11),
            text_color=("gray50", "#8493A8"),
            anchor="e"
        ).pack(fill="x", padx=18, pady=(3, 17))