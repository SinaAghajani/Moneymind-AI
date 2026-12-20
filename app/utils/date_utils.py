
from datetime import datetime
import jdatetime


def gregorian_to_jalali(value):
    if not value:
        value = datetime.now()

    jalali = jdatetime.date.fromgregorian(date=value.date())

    return jalali.strftime("%Y/%m/%d")


def jalali_to_gregorian(value):
    try:
        parts = value.strip().replace("-", "/").split("/")

        if len(parts) != 3:
            raise ValueError

        year, month, day = map(int, parts)

        jalali = jdatetime.date(year, month, day)
        gregorian = jalali.togregorian()

        return datetime(
            gregorian.year,
            gregorian.month,
            gregorian.day
        )

    except (ValueError, TypeError):
        raise ValueError("تاریخ شمسی معتبر نیست. مثال: ۱۴۰۵/۰۹/۲۸")


def format_toman(value):
    return f"{value:,} تومان"
