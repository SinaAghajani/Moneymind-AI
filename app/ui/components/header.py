
import customtkinter as ctk
import jdatetime


class PageHeader(ctk.CTkFrame):
    def __init__(self, master, title, subtitle):
        super().__init__(master, fg_color="transparent")

        self.pack(fill="x", pady=(0, 22))

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.pack(side="right", fill="x", expand=True)

        ctk.CTkLabel(
            right,
            text=title,
            font=("Vazirmatn", 24, "bold"),
            anchor="e"
        ).pack(anchor="e")

        ctk.CTkLabel(
            right,
            text=subtitle,
            font=("Vazirmatn", 12),
            text_color=("gray45", "#94A3B8"),
            anchor="e"
        ).pack(anchor="e", pady=(4, 0))

        today = jdatetime.date.today()
        date = today.strftime("%Y/%m/%d")

        ctk.CTkLabel(
            self,
            text=f"📅  {date}",
            font=("Vazirmatn", 12),
            text_color=("gray40", "#CBD5E1"),
            fg_color=("gray92", "#24344B"),
            corner_radius=10,
            padx=14,
            pady=9
        ).pack(side="left", padx=5)
