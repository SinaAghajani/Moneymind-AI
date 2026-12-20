from __future__ import annotations

import os
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    RTL_AVAILABLE = True
except ImportError:
    arabic_reshaper = None
    get_display = None
    RTL_AVAILABLE = False


def _jalali_date(value):
    try:
        import jdatetime
        if isinstance(value, datetime):
            value = value.date()
        return jdatetime.date.fromgregorian(date=value).strftime("%Y/%m/%d")
    except Exception:
        return value.strftime("%Y-%m-%d") if hasattr(value, "strftime") else str(value)


def _money(value):
    return f"{float(value or 0):,.0f} T"


def _rtl(value):
    text = str(value if value is not None else "")
    if RTL_AVAILABLE:
        return get_display(arabic_reshaper.reshape(text))
    return text


def _find_persian_font():
    candidates = [
        Path("assets/fonts/Vazirmatn-Regular.ttf"),
        Path("assets/fonts/Vazirmatn[wght].ttf"),
        Path("assets/Vazirmatn-Regular.ttf"),
        Path("Vazirmatn-Regular.ttf"),
        Path("C:/Windows/Fonts/Vazirmatn-Regular.ttf"),
        Path("C:/Windows/Fonts/tahoma.ttf"),
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return None


def _register_pdf_font():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font_path = _find_persian_font()
    if not font_path:
        return "Helvetica"

    try:
        if "MoneyMindPersian" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("MoneyMindPersian", font_path))
        return "MoneyMindPersian"
    except Exception:
        return "Helvetica"


def _excel_sheet(workbook, title, headers, rows, widths=None):
    sheet = workbook.create_sheet(title)
    sheet.sheet_view.rightToLeft = True
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"

    header_fill = PatternFill("solid", fgColor="0D9488")
    header_font = Font(name="Vazirmatn", bold=True, color="FFFFFF", size=11)
    body_font = Font(name="Vazirmatn", size=10)
    thin = Side(style="hair", color="D9E2EC")

    for col, header in enumerate(headers, 1):
        cell = sheet.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = Border(bottom=thin)

    for row_index, row in enumerate(rows, 2):
        for col_index, value in enumerate(row, 1):
            cell = sheet.cell(row=row_index, column=col_index, value=value)
            cell.font = body_font
            cell.alignment = Alignment(
                horizontal="right" if isinstance(value, str) else "center",
                vertical="center",
            )
            cell.border = Border(bottom=thin)
            if isinstance(value, (int, float)) and col_index > 1:
                cell.number_format = '#,##0;[Red]-#,##0'

    if widths:
        for index, width in enumerate(widths, 1):
            sheet.column_dimensions[get_column_letter(index)].width = width
    else:
        for index in range(1, len(headers) + 1):
            sheet.column_dimensions[get_column_letter(index)].width = 20

    sheet.row_dimensions[1].height = 28
    return sheet


def generate_excel_report(data, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()
    summary_sheet = workbook.active
    summary_sheet.title = "خلاصه مالی"
    summary_sheet.sheet_view.rightToLeft = True
    summary_sheet.column_dimensions["A"].width = 30
    summary_sheet.column_dimensions["B"].width = 24

    summary = data["summary"]
    start_label = _jalali_date(data["start_date"])
    end_label = _jalali_date(data["end_date"])

    summary_rows = [
        ("بازه گزارش", f"{start_label} تا {end_label}"),
        ("مجموع درآمد", summary["income"]),
        ("مجموع هزینه", summary["expense"]),
        ("مانده خالص بازه", summary["balance"]),
        ("تعداد کل تراکنش‌ها", summary["transaction_count"]),
        ("تعداد تراکنش‌های درآمد", summary["income_count"]),
        ("تعداد تراکنش‌های هزینه", summary["expense_count"]),
    ]

    summary_sheet.append(["عنوان", "مقدار"])
    for row in summary_rows:
        summary_sheet.append(list(row))

    for cell in summary_sheet[1]:
        cell.fill = PatternFill("solid", fgColor="0D9488")
        cell.font = Font(name="Vazirmatn", bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center")
    for row in summary_sheet.iter_rows(min_row=2):
        for cell in row:
            cell.font = Font(name="Vazirmatn", size=10)
            cell.alignment = Alignment(horizontal="right")
    for row_num in (3, 4, 5):
        summary_sheet.cell(row_num, 2).number_format = '#,##0;[Red]-#,##0'

    transaction_rows = [
        (
            _jalali_date(item["date"]),
            item["title"],
            item["type_label"],
            item["category"],
            item["account"],
            item["amount"],
            item["description"],
        )
        for item in data["transactions"]
    ]
    _excel_sheet(
        workbook,
        "تراکنش‌ها",
        ["تاریخ", "عنوان", "نوع", "دسته‌بندی", "حساب", "مبلغ (تومان)", "توضیحات"],
        transaction_rows,
        [16, 28, 14, 22, 20, 20, 36],
    )

    _excel_sheet(
        workbook,
        "دسته‌بندی‌ها",
        ["دسته‌بندی", "درآمد", "هزینه", "خالص"],
        [(x["category"], x["income"], x["expense"], x["net"]) for x in data["categories"]],
        [28, 20, 20, 20],
    )

    _excel_sheet(
        workbook,
        "حساب‌ها",
        ["حساب", "درآمد", "هزینه", "خالص"],
        [(x["account"], x["income"], x["expense"], x["net"]) for x in data["accounts"]],
        [28, 20, 20, 20],
    )

    _excel_sheet(
        workbook,
        "ماهانه",
        ["ماه میلادی", "درآمد", "هزینه", "خالص"],
        [(x["month"], x["income"], x["expense"], x["net"]) for x in data["monthly"]],
        [18, 20, 20, 20],
    )

    _excel_sheet(
        workbook,
        "بودجه‌ها",
        ["سال", "ماه", "دسته‌بندی", "سقف بودجه", "هزینه ثبت‌شده", "مانده", "درصد مصرف"],
        [
            (x["year"], x["month"], x["category"], x["limit"], x["spent"], x["remaining"], round(x["usage_percent"], 1))
            for x in data["budgets"]
        ],
        [12, 10, 26, 20, 20, 20, 16],
    )

    workbook.save(output_path)
    return str(output_path)


def generate_pdf_report(data, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    font_name = _register_pdf_font()
    page_size = landscape(A4)
    document = SimpleDocTemplate(
        str(output_path),
        pagesize=page_size,
        rightMargin=13 * mm,
        leftMargin=13 * mm,
        topMargin=13 * mm,
        bottomMargin=13 * mm,
        title="گزارش مالی MoneyMind",
        author="MoneyMind AI",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "MoneyMindTitle",
        parent=styles["Title"],
        fontName=font_name,
        fontSize=18,
        leading=25,
        alignment=TA_RIGHT,
        textColor=colors.HexColor("#0F766E"),
        spaceAfter=8,
    )
    normal_style = ParagraphStyle(
        "MoneyMindNormal",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=9,
        leading=14,
        alignment=TA_RIGHT,
    )
    section_style = ParagraphStyle(
        "MoneyMindSection",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=12,
        leading=18,
        alignment=TA_RIGHT,
        textColor=colors.HexColor("#0D9488"),
        spaceBefore=8,
        spaceAfter=6,
    )

    summary = data["summary"]
    story = [
        Paragraph(_rtl("گزارش مالی MoneyMind AI"), title_style),
        Paragraph(
            _rtl(f"بازه گزارش: {_jalali_date(data['start_date'])} تا {_jalali_date(data['end_date'])}"),
            normal_style,
        ),
        Spacer(1, 5 * mm),
    ]

    summary_table_data = [
        [_rtl("تعداد تراکنش‌ها"), _rtl("مانده خالص"), _rtl("مجموع هزینه"), _rtl("مجموع درآمد")],
        [
            f"{summary['transaction_count']:,}",
            _money(summary["balance"]),
            _money(summary["expense"]),
            _money(summary["income"]),
        ],
    ]
    summary_table = Table(summary_table_data, colWidths=[55 * mm] * 4, rowHeights=[10 * mm, 13 * mm])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0D9488")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D7E2E8")),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F0FDFA")),
    ]))
    story.extend([summary_table, Spacer(1, 6 * mm)])

    def add_table_section(title, headers, rows, widths=None):
        story.append(Paragraph(_rtl(title), section_style))
        if not rows:
            story.append(Paragraph(_rtl("اطلاعاتی برای نمایش وجود ندارد."), normal_style))
            story.append(Spacer(1, 3 * mm))
            return

        table_data = [[_rtl(value) for value in headers]]
        for row in rows:
            table_data.append([_rtl(value) if isinstance(value, str) else value for value in row])

        table = Table(table_data, colWidths=widths, repeatRows=1, hAlign="RIGHT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0D9488")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7E2E8")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.extend([table, Spacer(1, 4 * mm)])

    tx_rows = [
        (
            _jalali_date(x["date"]),
            x["title"],
            x["type_label"],
            x["category"],
            x["account"],
            _money(x["amount"]),
        )
        for x in data["transactions"]
    ]
    add_table_section(
        "تراکنش‌ها",
        ["تاریخ", "عنوان", "نوع", "دسته‌بندی", "حساب", "مبلغ"],
        tx_rows,
        [28 * mm, 52 * mm, 22 * mm, 43 * mm, 38 * mm, 35 * mm],
    )

    add_table_section(
        "جمع‌بندی دسته‌بندی‌ها",
        ["دسته‌بندی", "درآمد", "هزینه", "خالص"],
        [
            (x["category"], _money(x["income"]), _money(x["expense"]), _money(x["net"]))
            for x in data["categories"]
        ],
        [65 * mm, 55 * mm, 55 * mm, 55 * mm],
    )

    add_table_section(
        "وضعیت بودجه‌ها",
        ["ماه", "دسته‌بندی", "سقف بودجه", "هزینه", "مانده", "مصرف"],
        [
            (
                f"{x['year']}/{x['month']:02d}",
                x["category"],
                _money(x["limit"]),
                _money(x["spent"]),
                _money(x["remaining"]),
                f"{x['usage_percent']:.1f}%",
            )
            for x in data["budgets"]
        ],
        [25 * mm, 55 * mm, 45 * mm, 45 * mm, 45 * mm, 25 * mm],
    )

    document.build(story)
    return str(output_path)
