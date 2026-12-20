import customtkinter as ctk
import jdatetime

from datetime import datetime

from app.services.financial_insight_service import get_financial_insights


try:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib import font_manager
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False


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


COLORS = {
    "income": "#16A34A",
    "expense": "#EF4444",
    "balance": "#0D9488",
    "savings": "#6366F1",
    "success": "#16A34A",
    "warning": "#D97706",
    "danger": "#DC2626",
    "info": "#2563EB",
}


def money(value):
    try:
        return f"{float(value):,.0f} تومان"
    except (ValueError, TypeError):
        return "۰ تومان"


def number(value):
    try:
        return f"{float(value):,.0f}"
    except (ValueError, TypeError):
        return "۰"


def get_month_options():
    today = jdatetime.date.today()

    year = today.year
    month = today.month

    options = []

    for _ in range(24):
        label = f"{MONTHS[month - 1]} {year}"

        options.append({
            "label": label,
            "year": year,
            "month": month,
        })

        month -= 1

        if month == 0:
            month = 12
            year -= 1

    return options


def jalali_month_range(year, month):
    """Return (start, end, previous_start) as Python datetimes.

    `start` is the first moment of the Jalali month, `end` is the first
    moment of the following Jalali month, and `previous_start` is the
    first moment of the previous Jalali month. All three are Gregorian
    datetimes suitable for filtering SQLite rows.
    """

    start_date = jdatetime.date(year, month, 1)

    if month == 12:
        next_date = jdatetime.date(year + 1, 1, 1)
    else:
        next_date = jdatetime.date(year, month + 1, 1)

    if month == 1:
        previous_date = jdatetime.date(year - 1, 12, 1)
    else:
        previous_date = jdatetime.date(year, month - 1, 1)

    start = datetime.combine(
        start_date.togregorian(),
        datetime.min.time(),
    )

    end = datetime.combine(
        next_date.togregorian(),
        datetime.min.time(),
    )

    previous_start = datetime.combine(
        previous_date.togregorian(),
        datetime.min.time(),
    )

    return start, end, previous_start


class InsightsPage(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(
            parent,
            fg_color="transparent",
        )

        self.pack(
            fill="both",
            expand=True,
        )

        self.month_options = get_month_options()
        self.selected_option = self.month_options[0]

        self.data = None
        self.chart_widgets = []

        self.create_layout()
        self.refresh()

    # --------------------------------------------------
    # Main layout
    # --------------------------------------------------

    def create_layout(self):
        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=("#CBD5E1", "#475569"),
        )

        self.scroll.pack(
            fill="both",
            expand=True,
            padx=28,
            pady=24,
        )

        self.create_header()
        self.create_summary()
        self.create_comparison()
        self.create_charts()
        self.create_largest_expense()
        self.create_budgets()
        self.create_insights()

    # --------------------------------------------------
    # Header
    # --------------------------------------------------

    def create_header(self):
        header = ctk.CTkFrame(
            self.scroll,
            fg_color="transparent",
        )

        header.pack(
            fill="x",
            pady=(0, 24),
        )

        header.grid_columnconfigure(0, weight=1)

        title_frame = ctk.CTkFrame(
            header,
            fg_color="transparent",
        )

        title_frame.grid(
            row=0,
            column=1,
            sticky="e",
        )

        ctk.CTkLabel(
            title_frame,
            text="تحلیل هوشمند مالی",
            font=("Vazirmatn", 24, "bold"),
            text_color=("gray15", "white"),
        ).pack(anchor="e")

        ctk.CTkLabel(
            title_frame,
            text="بررسی وضعیت مالی، شناسایی الگوها و دریافت پیشنهادهای هوشمند",
            font=("Vazirmatn", 11),
            text_color=("gray45", "#94A3B8"),
        ).pack(anchor="e", pady=(5, 0))

        controls = ctk.CTkFrame(
            header,
            fg_color="transparent",
        )

        controls.grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.month_var = ctk.StringVar(
            value=self.selected_option["label"],
        )

        self.month_menu = ctk.CTkOptionMenu(
            controls,
            values=[
                item["label"]
                for item in self.month_options
            ],
            variable=self.month_var,
            command=self.on_month_change,
            width=145,
            height=38,
            font=("Vazirmatn", 11),
            dropdown_font=("Vazirmatn", 11),
            fg_color="#0D9488",
            button_color="#0F766E",
            button_hover_color="#115E59",
            dropdown_hover_color="#0D9488",
        )

        self.month_menu.pack(
            side="right",
            padx=(8, 0),
        )

        self.refresh_button = ctk.CTkButton(
            controls,
            text="به‌روزرسانی",
            width=110,
            height=38,
            font=("Vazirmatn", 11),
            fg_color=("#E2E8F0", "#26364C"),
            hover_color=("#CBD5E1", "#334155"),
            text_color=("#334155", "#E2E8F0"),
            command=self.refresh,
        )

        self.refresh_button.pack(side="right")

    # --------------------------------------------------
    # Section helpers
    # --------------------------------------------------

    def create_section_title(self, parent, title, subtitle=None):
        frame = ctk.CTkFrame(
            parent,
            fg_color="transparent",
        )

        frame.pack(
            fill="x",
            pady=(18, 12),
        )

        ctk.CTkLabel(
            frame,
            text=title,
            font=("Vazirmatn", 16, "bold"),
            text_color=("gray15", "white"),
        ).pack(anchor="e")

        if subtitle:
            ctk.CTkLabel(
                frame,
                text=subtitle,
                font=("Vazirmatn", 10),
                text_color=("gray45", "#94A3B8"),
            ).pack(
                anchor="e",
                pady=(4, 0),
            )

        return frame

    def create_card(self, parent, padx=8, pady=8):
        return ctk.CTkFrame(
            parent,
            corner_radius=16,
            fg_color=("white", "#182438"),
            border_width=1,
            border_color=("#E2E8F0", "#26364C"),
        )

    # --------------------------------------------------
    # Summary cards
    # --------------------------------------------------

    def create_summary(self):
        self.create_section_title(
            self.scroll,
            "خلاصه وضعیت مالی",
            "نمای کلی عملکرد مالی در ماه انتخاب‌شده",
        )

        self.summary_frame = ctk.CTkFrame(
            self.scroll,
            fg_color="transparent",
        )

        self.summary_frame.pack(
            fill="x",
            pady=(0, 4),
        )

        for column in range(4):
            self.summary_frame.grid_columnconfigure(
                column,
                weight=1,
            )

        self.summary_cards = {}

        cards = [
            ("income", "درآمد کل", "۰ تومان", COLORS["income"], "↙"),
            ("expense", "هزینه کل", "۰ تومان", COLORS["expense"], "↗"),
            ("balance", "تراز مالی", "۰ تومان", COLORS["balance"], "◈"),
            ("savings", "نرخ پس‌انداز", "۰٪", COLORS["savings"], "%"),
        ]

        for index, (key, title, value, color, symbol) in enumerate(cards):
            card = self.create_card(self.summary_frame)

            card.grid(
                row=0,
                column=index,
                sticky="nsew",
                padx=6,
                pady=5,
            )

            content = ctk.CTkFrame(
                card,
                fg_color="transparent",
            )

            content.pack(
                fill="both",
                expand=True,
                padx=15,
                pady=16,
            )

            top = ctk.CTkFrame(
                content,
                fg_color="transparent",
            )

            top.pack(fill="x")

            ctk.CTkLabel(
                top,
                text=symbol,
                font=("Vazirmatn", 19, "bold"),
                text_color=color,
            ).pack(side="right")

            ctk.CTkLabel(
                top,
                text=title,
                font=("Vazirmatn", 11),
                text_color=("gray45", "#94A3B8"),
            ).pack(
                side="right",
                padx=8,
            )

            value_label = ctk.CTkLabel(
                content,
                text=value,
                font=("Vazirmatn", 15, "bold"),
                text_color=("gray15", "white"),
            )

            value_label.pack(
                anchor="e",
                pady=(15, 0),
            )

            self.summary_cards[key] = value_label

    # --------------------------------------------------
    # Monthly comparison
    # --------------------------------------------------

    def create_comparison(self):
        self.create_section_title(
            self.scroll,
            "مقایسه با ماه گذشته",
            "تغییرات درآمد و هزینه نسبت به دوره قبل",
        )

        self.comparison_frame = ctk.CTkFrame(
            self.scroll,
            fg_color="transparent",
        )

        self.comparison_frame.pack(
            fill="x",
            pady=(0, 5),
        )

        self.comparison_frame.grid_columnconfigure(
            (0, 1),
            weight=1,
        )

        self.comparison_cards = {}

        items = [
            ("income", "تغییر درآمد", "۰٪"),
            ("expense", "تغییر هزینه", "۰٪"),
        ]

        for index, (key, title, value) in enumerate(items):
            card = self.create_card(self.comparison_frame)

            card.grid(
                row=0,
                column=index,
                sticky="nsew",
                padx=6,
                pady=5,
            )

            content = ctk.CTkFrame(
                card,
                fg_color="transparent",
            )

            content.pack(
                fill="both",
                expand=True,
                padx=18,
                pady=14,
            )

            ctk.CTkLabel(
                content,
                text=title,
                font=("Vazirmatn", 11),
                text_color=("gray45", "#94A3B8"),
            ).pack(anchor="e")

            value_label = ctk.CTkLabel(
                content,
                text=value,
                font=("Vazirmatn", 19, "bold"),
                text_color=("gray15", "white"),
            )

            value_label.pack(
                anchor="e",
                pady=(8, 0),
            )

            description_label = ctk.CTkLabel(
                content,
                text="نسبت به ماه گذشته",
                font=("Vazirmatn", 10),
                text_color=("gray50", "#94A3B8"),
            )

            description_label.pack(
                anchor="e",
                pady=(4, 0),
            )

            self.comparison_cards[key] = {
                "value": value_label,
                "description": description_label,
            }

    # --------------------------------------------------
    # Charts
    # --------------------------------------------------

    def create_charts(self):
        self.create_section_title(
            self.scroll,
            "نمودارهای تحلیلی",
            "بررسی توزیع هزینه‌ها و روند مخارج روزانه",
        )

        self.charts_frame = ctk.CTkFrame(
            self.scroll,
            fg_color="transparent",
        )

        self.charts_frame.pack(
            fill="x",
            pady=(0, 5),
        )

        self.charts_frame.grid_columnconfigure(
            (0, 1),
            weight=1,
        )

        self.category_chart_frame = self.create_card(
            self.charts_frame,
        )

        self.category_chart_frame.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=6,
            pady=5,
        )

        self.daily_chart_frame = self.create_card(
            self.charts_frame,
        )

        self.daily_chart_frame.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=6,
            pady=5,
        )

        for frame, title in [
            (self.category_chart_frame, "ترکیب هزینه‌ها"),
            (self.daily_chart_frame, "روند هزینه روزانه"),
        ]:
            title_label = ctk.CTkLabel(
                frame,
                text=title,
                font=("Vazirmatn", 13, "bold"),
                text_color=("gray15", "white"),
            )
            title_label.pack(
                anchor="e",
                padx=16,
                pady=(14, 0),
            )
            title_label._is_chart_title = True

    def clear_chart(self, frame):
        for widget in frame.winfo_children():
            if getattr(widget, "_is_chart_title", False):
                continue
            widget.destroy()

        self.chart_widgets = [
            canvas
            for canvas in self.chart_widgets
            if canvas.get_tk_widget().winfo_exists()
        ]

    def get_chart_colors(self):
        if ctk.get_appearance_mode() == "Dark":
            return {
                "background": "#182438",
                "text": "#E2E8F0",
                "grid": "#334155",
                "line": "#2DD4BF",
            }

        return {
            "background": "#FFFFFF",
            "text": "#334155",
            "grid": "#E2E8F0",
            "line": "#0D9488",
        }

    def get_chart_font(self):
        if not MATPLOTLIB_AVAILABLE:
            return None

        try:
            font_path = font_manager.findfont(
                font_manager.FontProperties(
                    family="Vazirmatn",
                ),
                fallback_to_default=False,
            )

            return font_manager.FontProperties(
                fname=font_path,
            )

        except Exception:
            return None

    def show_chart_message(self, frame, message):
        label = ctk.CTkLabel(
            frame,
            text=message,
            font=("Vazirmatn", 11),
            text_color=("gray50", "#94A3B8"),
        )
        label.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=35,
        )

    def render_category_chart(self):
        self.clear_chart(self.category_chart_frame)

        if not MATPLOTLIB_AVAILABLE:
            self.show_chart_message(
                self.category_chart_frame,
                "برای نمایش نمودار، Matplotlib نصب شود.",
            )
            return

        categories = self.data["current"]["category_breakdown"]

        if not categories:
            self.show_chart_message(
                self.category_chart_frame,
                "هنوز هزینه‌ای برای تحلیل ثبت نشده است",
            )
            return

        categories = categories[:7]
        categories.reverse()

        colors = self.get_chart_colors()
        font = self.get_chart_font()

        figure = Figure(
            figsize=(5, 3.1),
            dpi=95,
            facecolor=colors["background"],
        )

        axis = figure.add_subplot(111)

        names = [
            item["name"]
            for item in categories
        ]

        amounts = [
            item["amount"]
            for item in categories
        ]

        bars = axis.barh(
            names,
            amounts,
            color="#0D9488",
            height=0.55,
        )

        axis.set_facecolor(colors["background"])

        axis.tick_params(
            axis="both",
            colors=colors["text"],
            labelsize=8,
        )

        axis.xaxis.grid(
            True,
            linestyle="--",
            alpha=0.25,
            color=colors["grid"],
        )

        axis.set_axisbelow(True)

        for spine in axis.spines.values():
            spine.set_visible(False)

        if font:
            for label in axis.get_yticklabels():
                label.set_fontproperties(font)

        for bar, amount in zip(bars, amounts):
            axis.text(
                bar.get_width(),
                bar.get_y() + bar.get_height() / 2,
                f" {number(amount)}",
                va="center",
                ha="left",
                fontsize=7,
                color=colors["text"],
            )

        figure.tight_layout(pad=1.5)

        canvas = FigureCanvasTkAgg(
            figure,
            master=self.category_chart_frame,
        )

        canvas.draw()

        canvas.get_tk_widget().pack(
            fill="both",
            expand=True,
            padx=8,
            pady=8,
        )

        self.chart_widgets.append(canvas)

    def render_daily_chart(self):
        self.clear_chart(self.daily_chart_frame)

        if not MATPLOTLIB_AVAILABLE:
            self.show_chart_message(
                self.daily_chart_frame,
                "برای نمایش نمودار، Matplotlib نصب شود.",
            )
            return

        daily = self.data["current"]["daily_breakdown"]

        if not daily:
            self.show_chart_message(
                self.daily_chart_frame,
                "هنوز اطلاعات روزانه‌ای ثبت نشده است",
            )
            return

        colors = self.get_chart_colors()

        figure = Figure(
            figsize=(5, 3.1),
            dpi=95,
            facecolor=colors["background"],
        )

        axis = figure.add_subplot(111)

        days = [
            item["day"]
            for item in daily
        ]

        amounts = [
            item["amount"]
            for item in daily
        ]

        axis.plot(
            days,
            amounts,
            color=colors["line"],
            linewidth=2.2,
            marker="o",
            markersize=4,
        )

        axis.fill_between(
            days,
            amounts,
            color=colors["line"],
            alpha=0.12,
        )

        axis.set_facecolor(colors["background"])

        axis.tick_params(
            axis="both",
            colors=colors["text"],
            labelsize=8,
        )

        axis.set_xlabel(
            "روز ماه",
            color=colors["text"],
            fontsize=8,
        )

        axis.set_ylabel(
            "مبلغ هزینه",
            color=colors["text"],
            fontsize=8,
        )

        axis.grid(
            True,
            linestyle="--",
            alpha=0.25,
            color=colors["grid"],
        )

        for spine in axis.spines.values():
            spine.set_visible(False)

        figure.tight_layout(pad=1.5)

        canvas = FigureCanvasTkAgg(
            figure,
            master=self.daily_chart_frame,
        )

        canvas.draw()

        canvas.get_tk_widget().pack(
            fill="both",
            expand=True,
            padx=8,
            pady=8,
        )

        self.chart_widgets.append(canvas)

    # --------------------------------------------------
    # Largest expense
    # --------------------------------------------------

    def create_largest_expense(self):
        self.create_section_title(
            self.scroll,
            "بزرگ‌ترین هزینه",
            "بیشترین تراکنش هزینه‌ای در ماه انتخاب‌شده",
        )

        self.largest_frame = self.create_card(self.scroll)

        self.largest_frame.pack(
            fill="x",
            pady=(0, 5),
        )

        self.largest_content = ctk.CTkFrame(
            self.largest_frame,
            fg_color="transparent",
        )

        self.largest_content.pack(
            fill="x",
            padx=18,
            pady=16,
        )

    def render_largest_expense(self):
        for widget in self.largest_content.winfo_children():
            widget.destroy()

        largest = self.data["current"]["largest_expense"]

        if not largest:
            ctk.CTkLabel(
                self.largest_content,
                text="در این ماه هزینه‌ای ثبت نشده است",
                font=("Vazirmatn", 11),
                text_color=("gray45", "#94A3B8"),
            ).pack(anchor="e")
            return

        date_value = largest.get("date")

        try:
            date_text = date_value.strftime("%Y/%m/%d")
        except AttributeError:
            date_text = "نامشخص"

        ctk.CTkLabel(
            self.largest_content,
            text=largest.get("title") or "بدون عنوان",
            font=("Vazirmatn", 13, "bold"),
            text_color=("gray15", "white"),
        ).pack(anchor="e")

        ctk.CTkLabel(
            self.largest_content,
            text=money(largest.get("amount", 0)),
            font=("Vazirmatn", 18, "bold"),
            text_color="#EF4444",
        ).pack(
            anchor="e",
            pady=(8, 3),
        )

        ctk.CTkLabel(
            self.largest_content,
            text=f'{largest.get("category", "بدون دسته")}  |  {date_text}',
            font=("Vazirmatn", 10),
            text_color=("gray45", "#94A3B8"),
        ).pack(anchor="e")

    # --------------------------------------------------
    # Budgets
    # --------------------------------------------------

    def create_budgets(self):
        self.create_section_title(
            self.scroll,
            "وضعیت بودجه‌ها",
            "میزان مصرف بودجه در دسته‌بندی‌های مختلف",
        )

        self.budgets_frame = ctk.CTkFrame(
            self.scroll,
            fg_color="transparent",
        )

        self.budgets_frame.pack(
            fill="x",
            pady=(0, 5),
        )

    def render_budgets(self):
        for widget in self.budgets_frame.winfo_children():
            widget.destroy()

        budgets = self.data["budgets"]

        if not budgets:
            card = self.create_card(self.budgets_frame)
            card.pack(fill="x", padx=5, pady=5)

            ctk.CTkLabel(
                card,
                text="برای این ماه بودجه‌ای تعریف نشده است",
                font=("Vazirmatn", 11),
                text_color=("gray45", "#94A3B8"),
            ).pack(
                padx=15,
                pady=20,
                anchor="e",
            )
            return

        for budget in budgets:
            card = self.create_card(self.budgets_frame)

            card.pack(
                fill="x",
                padx=5,
                pady=5,
            )

            content = ctk.CTkFrame(
                card,
                fg_color="transparent",
            )

            content.pack(
                fill="x",
                padx=16,
                pady=14,
            )

            header = ctk.CTkFrame(
                content,
                fg_color="transparent",
            )

            header.pack(fill="x")

            ctk.CTkLabel(
                header,
                text=budget["category_name"],
                font=("Vazirmatn", 12, "bold"),
                text_color=("gray15", "white"),
            ).pack(side="right")

            percentage = budget.get("percentage", 0)

            if budget.get("exceeded"):
                status = "عبور از بودجه"
                color = "#DC2626"
            elif percentage >= 80:
                status = "نزدیک به سقف"
                color = "#D97706"
            else:
                status = "وضعیت مناسب"
                color = "#16A34A"

            ctk.CTkLabel(
                header,
                text=status,
                font=("Vazirmatn", 10, "bold"),
                text_color=color,
            ).pack(side="left")

            progress = min(
                max(percentage / 100, 0),
                1,
            )

            progress_bar = ctk.CTkProgressBar(
                content,
                height=9,
                corner_radius=10,
                progress_color=color,
                fg_color=("#E2E8F0", "#334155"),
            )

            progress_bar.pack(
                fill="x",
                pady=(13, 9),
            )

            progress_bar.set(progress)

            footer = ctk.CTkFrame(
                content,
                fg_color="transparent",
            )

            footer.pack(fill="x")

            ctk.CTkLabel(
                footer,
                text=f"{percentage:.1f}٪ مصرف شده",
                font=("Vazirmatn", 10),
                text_color=color,
            ).pack(side="right")

            ctk.CTkLabel(
                footer,
                text=f'هزینه: {money(budget.get("spent", 0))}',
                font=("Vazirmatn", 10),
                text_color=("gray45", "#94A3B8"),
            ).pack(side="left")

            remaining = budget.get("remaining", 0)

            if remaining >= 0:
                remaining_text = f"مانده: {money(remaining)}"
            else:
                remaining_text = f"اضافه‌هزینه: {money(abs(remaining))}"

            ctk.CTkLabel(
                content,
                text=remaining_text,
                font=("Vazirmatn", 10),
                text_color=("gray45", "#94A3B8"),
            ).pack(
                anchor="e",
                pady=(7, 0),
            )

    # --------------------------------------------------
    # Smart insights
    # --------------------------------------------------

    def create_insights(self):
        self.create_section_title(
            self.scroll,
            "پیشنهادها و هشدارهای هوشمند",
            "تحلیل خودکار اطلاعات مالی و پیشنهادهایی برای مدیریت بهتر پول",
        )

        self.insights_frame = ctk.CTkFrame(
            self.scroll,
            fg_color="transparent",
        )

        self.insights_frame.pack(
            fill="x",
            pady=(0, 15),
        )

    def render_insights(self):
        for widget in self.insights_frame.winfo_children():
            widget.destroy()

        insights = self.data.get("insights") or []

        if not insights:
            self.show_empty_insights()
            return

        styles = {
            "success": {
                "color": "#16A34A",
                "background": ("#F0FDF4", "#123126"),
                "symbol": "✓",
            },
            "warning": {
                "color": "#D97706",
                "background": ("#FFFBEB", "#352A19"),
                "symbol": "!",
            },
            "danger": {
                "color": "#DC2626",
                "background": ("#FEF2F2", "#351D26"),
                "symbol": "⚠",
            },
            "info": {
                "color": "#2563EB",
                "background": ("#EFF6FF", "#192C46"),
                "symbol": "i",
            },
        }

        for insight in insights:
            style = styles.get(
                insight.get("type"),
                styles["info"],
            )

            card = ctk.CTkFrame(
                self.insights_frame,
                corner_radius=14,
                fg_color=style["background"],
            )

            card.pack(
                fill="x",
                padx=5,
                pady=5,
            )

            content = ctk.CTkFrame(
                card,
                fg_color="transparent",
            )

            content.pack(
                fill="x",
                padx=16,
                pady=13,
            )

            header = ctk.CTkFrame(
                content,
                fg_color="transparent",
            )

            header.pack(fill="x")

            ctk.CTkLabel(
                header,
                text=style["symbol"],
                font=("Vazirmatn", 15, "bold"),
                text_color=style["color"],
            ).pack(side="right")

            ctk.CTkLabel(
                header,
                text=insight.get("title", ""),
                font=("Vazirmatn", 12, "bold"),
                text_color=style["color"],
            ).pack(
                side="right",
                padx=8,
            )

            ctk.CTkLabel(
                content,
                text=insight.get("message", ""),
                font=("Vazirmatn", 11),
                text_color=("gray20", "#E2E8F0"),
                justify="right",
                anchor="e",
                wraplength=850,
            ).pack(
                fill="x",
                anchor="e",
                pady=(8, 0),
            )

    def show_empty_insights(self):
        card = self.create_card(self.insights_frame)

        card.pack(
            fill="x",
            padx=5,
            pady=5,
        )

        ctk.CTkLabel(
            card,
            text="در حال حاضر پیشنهاد جدیدی برای نمایش وجود ندارد.",
            font=("Vazirmatn", 11),
            text_color=("gray45", "#94A3B8"),
        ).pack(
            padx=15,
            pady=20,
            anchor="e",
        )

    # --------------------------------------------------
    # Data update
    # --------------------------------------------------

    def on_month_change(self, value):
        for option in self.month_options:
            if option["label"] == value:
                self.selected_option = option
                break

        self.refresh()

    def update_summary(self):
        current = self.data["current"]

        self.summary_cards["income"].configure(
            text=money(current.get("income", 0)),
        )

        self.summary_cards["expense"].configure(
            text=money(current.get("expense", 0)),
        )

        balance = current.get("balance", 0)

        self.summary_cards["balance"].configure(
            text=money(balance),
            text_color=(
                "#16A34A"
                if balance >= 0
                else "#EF4444"
            ),
        )

        self.summary_cards["savings"].configure(
            text=f'{current.get("savings_rate", 0)}٪',
        )

    def update_comparison(self):
        changes = {
            "income": self.data.get("income_change"),
            "expense": self.data.get("expense_change"),
        }

        for key, value in changes.items():
            label = self.comparison_cards[key]["value"]
            description = self.comparison_cards[key]["description"]

            if value is None:
                label.configure(
                    text="داده کافی نیست",
                    text_color=("gray45", "#94A3B8"),
                )
                description.configure(
                    text="مقایسه درصدی امکان‌پذیر نیست",
                )
                continue

            try:
                value = float(value)
            except (TypeError, ValueError):
                label.configure(
                    text="داده نامعتبر",
                    text_color=("gray45", "#94A3B8"),
                )
                description.configure(
                    text="مقایسه درصدی امکان‌پذیر نیست",
                )
                continue

            if value > 0:
                symbol = "↑"
                color = "#16A34A" if key == "income" else "#DC2626"
            elif value < 0:
                symbol = "↓"
                color = "#DC2626" if key == "income" else "#16A34A"
            else:
                symbol = "—"
                color = "#64748B"

            label.configure(
                text=f"{symbol} {abs(value):.1f}٪",
                text_color=color,
            )

            description.configure(
                text="افزایش نسبت به ماه گذشته"
                if value > 0
                else "کاهش نسبت به ماه گذشته"
                if value < 0
                else "بدون تغییر نسبت به ماه گذشته",
            )

    def refresh(self):
        self.refresh_button.configure(
            state="disabled",
            text="در حال تحلیل...",
        )

        try:
            jalali_year = self.selected_option["year"]
            jalali_month = self.selected_option["month"]

            start, end, previous_start = jalali_month_range(
                jalali_year,
                jalali_month,
            )

            self.data = get_financial_insights(
                start_date=start,
                end_date=end,
                previous_start_date=previous_start,
                previous_end_date=start,
                budget_year=start.year,
                budget_month=start.month,
            )

            self.update_summary()
            self.update_comparison()

            self.render_category_chart()
            self.render_daily_chart()

            self.render_largest_expense()
            self.render_budgets()
            self.render_insights()

        except Exception as error:
            import traceback
            traceback.print_exc()

            self.show_error(
                f"خطا در دریافت اطلاعات تحلیلی:\n{error}"
            )

        finally:
            self.refresh_button.configure(
                state="normal",
                text="به‌روزرسانی",
            )

    def show_error(self, message):
        for widget in self.insights_frame.winfo_children():
            widget.destroy()

        card = ctk.CTkFrame(
            self.insights_frame,
            corner_radius=14,
            fg_color=("#FEF2F2", "#351D26"),
        )

        card.pack(
            fill="x",
            padx=5,
            pady=5,
        )

        ctk.CTkLabel(
            card,
            text=message,
            font=("Vazirmatn", 11),
            text_color="#DC2626",
            justify="right",
            anchor="e",
            wraplength=850,
        ).pack(
            fill="x",
            padx=15,
            pady=18,
        )