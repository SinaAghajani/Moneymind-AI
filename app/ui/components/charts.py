
import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class FinanceCharts(ctk.CTkFrame):
    def __init__(self, master, data=None):
        super().__init__(master, fg_color="transparent")

        self.data = data or {}

        self.grid_columnconfigure((0, 1), weight=1)

        self.line_card = ctk.CTkFrame(
            self,
            corner_radius=18,
            fg_color=("white", "#182438")
        )
        self.line_card.grid(
            row=0, column=0, sticky="nsew", padx=(0, 8)
        )

        self.pie_card = ctk.CTkFrame(
            self,
            corner_radius=18,
            fg_color=("white", "#182438")
        )
        self.pie_card.grid(
            row=0, column=1, sticky="nsew", padx=(8, 0)
        )

        ctk.CTkLabel(
            self.line_card,
            text="روند درآمد و هزینه",
            font=("Vazirmatn", 14, "bold")
        ).pack(anchor="e", padx=18, pady=(15, 0))

        ctk.CTkLabel(
            self.pie_card,
            text="ترکیب هزینه‌ها",
            font=("Vazirmatn", 14, "bold")
        ).pack(anchor="e", padx=18, pady=(15, 0))

        self.create_line_chart()
        self.create_pie_chart()
        self.update_data(self.data)

    def get_colors(self):
        if ctk.get_appearance_mode() == "Dark":
            return "#182438", "#F1F5F9", "#94A3B8", "#334155"

        return "#FFFFFF", "#1F2937", "#64748B", "#E2E8F0"

    def create_line_chart(self):
        bg, text, grid, _ = self.get_colors()

        self.line_figure = Figure(figsize=(5, 2.7), dpi=90)
        self.line_figure.patch.set_facecolor(bg)

        self.line_ax = self.line_figure.add_subplot(111)
        self.line_ax.set_facecolor(bg)

        self.line_canvas = FigureCanvasTkAgg(
            self.line_figure,
            master=self.line_card
        )

        self.line_canvas.get_tk_widget().pack(
            fill="both", expand=True, padx=10, pady=8
        )

    def create_pie_chart(self):
        bg, text, _, _ = self.get_colors()

        self.pie_figure = Figure(figsize=(4.5, 2.7), dpi=90)
        self.pie_figure.patch.set_facecolor(bg)

        self.pie_ax = self.pie_figure.add_subplot(111)
        self.pie_ax.set_facecolor(bg)

        self.pie_canvas = FigureCanvasTkAgg(
            self.pie_figure,
            master=self.pie_card
        )

        self.pie_canvas.get_tk_widget().pack(
            fill="both", expand=True, padx=10, pady=8
        )

    def update_data(self, data):
        self.data = data or {}

        bg, text, grid, _ = self.get_colors()

        self.line_ax.clear()
        self.pie_ax.clear()

        monthly_data = self.data.get("monthly_chart", [])

        labels = [item["label"] for item in monthly_data]
        income = [
            item["income"] / 1_000_000
            for item in monthly_data
        ]
        expenses = [
            item["expense"] / 1_000_000
            for item in monthly_data
        ]

        if labels:
            positions = list(range(len(labels)))

            self.line_ax.plot(
                positions,
                income,
                marker="o",
                linewidth=2.5,
                color="#22C55E",
                label="درآمد"
            )

            self.line_ax.plot(
                positions,
                expenses,
                marker="o",
                linewidth=2.5,
                color="#F97316",
                label="هزینه"
            )

            self.line_ax.set_xticks(positions)
            self.line_ax.set_xticklabels(labels, fontsize=8)

            self.line_ax.legend(
                loc="upper left",
                frameon=False,
                fontsize=8,
                labelcolor=text
            )
        else:
            self.line_ax.text(
                0.5, 0.5,
                "اطلاعاتی برای نمایش وجود ندارد",
                ha="center",
                va="center",
                color=text,
                transform=self.line_ax.transAxes,
                fontsize=9
            )

        self.line_ax.tick_params(
            axis="both",
            colors=text,
            labelsize=8
        )

        self.line_ax.grid(
            axis="y",
            color=grid,
            alpha=0.5
        )

        for spine in self.line_ax.spines.values():
            spine.set_visible(False)

        self.line_ax.set_ylabel(
            "میلیون تومان",
            color=text,
            fontsize=8
        )

        categories = self.data.get("expense_categories", [])

        values = [item["amount"] for item in categories]
        category_labels = [item["name"] for item in categories]
        colors = [item["color"] for item in categories]

        if values and sum(values) > 0:
            self.pie_ax.pie(
                values,
                labels=category_labels,
                colors=colors,
                autopct="%1.0f%%",
                startangle=90,
                textprops={
                    "color": text,
                    "fontsize": 8
                },
                wedgeprops={
                    "width": 0.42,
                    "edgecolor": bg
                }
            )
        else:
            self.pie_ax.text(
                0.5, 0.5,
                "هنوز هزینه‌ای ثبت نشده است",
                ha="center",
                va="center",
                color=text,
                fontsize=9,
                transform=self.pie_ax.transAxes
            )

        self.line_figure.tight_layout(pad=2)
        self.pie_figure.tight_layout(pad=1)

        self.line_canvas.draw_idle()
        self.pie_canvas.draw_idle()

    def refresh_theme(self):
        self.update_data(self.data)
