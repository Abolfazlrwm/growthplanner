"""Gregorian <-> Jalali helpers, plus a Saturday-first month grid for the calendar."""
import datetime as dt

import jdatetime
from django.utils import timezone

JALALI_MONTHS = (
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
)
# jdatetime weekday(): Saturday = 0 ... Friday = 6
JALALI_WEEKDAYS = ("شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه")
FRIDAY_WEEKDAY = 6
_PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

# Supported calendar span, shared with the NL parser and the month view: Jalali 1300-1599
# (Gregorian 1921-03-21 .. 2221-03-20). jdatetime cannot represent dates far outside it.
MIN_JALALI_YEAR = 1300
MAX_JALALI_YEAR = 1599
PLANNER_MIN_DATE = jdatetime.date(MIN_JALALI_YEAR, 1, 1).togregorian()
PLANNER_MAX_DATE = jdatetime.date(MAX_JALALI_YEAR + 1, 1, 1).togregorian() - dt.timedelta(days=1)


def is_planner_date(value: dt.date) -> bool:
    """True when `value` lies inside the supported Jalali 1300-1599 span."""
    if isinstance(value, dt.datetime):
        value = value.date()
    return PLANNER_MIN_DATE <= value <= PLANNER_MAX_DATE


def shift_planner_day(day: dt.date, days: int) -> dt.date | None:
    """Return a supported neighbour, or None for invalid sources or destinations."""
    if isinstance(day, dt.datetime):
        day = day.date()
    if not is_planner_date(day):
        return None
    # Check the offset first: even a legacy date or a large jump must not overflow.
    if not (PLANNER_MIN_DATE - day).days <= days <= (PLANNER_MAX_DATE - day).days:
        return None
    return day + dt.timedelta(days=days)


def validate_planner_date(value: dt.date) -> None:
    """Model/form/serializer validator for every user-entered planner date."""
    from django.core.exceptions import ValidationError

    if value is not None and not is_planner_date(value):
        raise ValidationError(
            "تاریخ باید بین %(min)s و %(max)s باشد.",
            code="date_out_of_range",
            params={"min": PLANNER_MIN_DATE.isoformat(), "max": PLANNER_MAX_DATE.isoformat()},
        )


def parse_planner_date(raw) -> dt.date | None:
    """Parse an ISO date from a URL or form value; None when malformed or out of range."""
    if not isinstance(raw, str):
        return None
    try:
        value = dt.date.fromisoformat(raw.strip())
    except ValueError:
        return None
    return value if is_planner_date(value) else None


def to_jalali(value: dt.date) -> jdatetime.date:
    """Convert a date or datetime (aware datetimes use the current timezone)."""
    if isinstance(value, dt.datetime):  # check first: datetime is a date subclass
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        value = value.date()
    return jdatetime.date.fromgregorian(date=value)


def format_jalali(value: dt.date, with_weekday: bool = True, persian_digits: bool = True) -> str:
    """Return e.g. 'پنجشنبه ۲ مهر ۱۴۰۵'."""
    j = to_jalali(value)
    text = f"{j.day} {JALALI_MONTHS[j.month - 1]} {j.year}"
    if with_weekday:
        text = f"{JALALI_WEEKDAYS[j.weekday()]} {text}"
    return text.translate(_PERSIAN_DIGITS) if persian_digits else text


def to_persian_digits(value) -> str:
    return str(value).translate(_PERSIAN_DIGITS)


def _add_jalali_month(year: int, month: int, delta: int) -> tuple[int, int]:
    """Add `delta` months to a (jalali year, month), wrapping the year."""
    index = (month - 1) + delta
    return year + index // 12, index % 12 + 1


def jalali_month_bounds(year: int, month: int) -> tuple[dt.date, int]:
    """Return (first day of the jalali month as a Gregorian date, day count)."""
    first_greg = jdatetime.date(year, month, 1).togregorian()
    next_year, next_month = _add_jalali_month(year, month, 1)
    next_first_greg = jdatetime.date(next_year, next_month, 1).togregorian()
    return first_greg, (next_first_greg - first_greg).days


def build_month_grid(year: int, month: int) -> list[list[dict]]:
    """Weeks (Saturday -> Friday) of dicts: gregorian date, jalali day, in_month, is_holiday."""
    first_greg, day_count = jalali_month_bounds(year, month)
    start_weekday = to_jalali(first_greg).weekday()  # 0 = Saturday
    grid_start = first_greg - dt.timedelta(days=start_weekday)

    last_greg = first_greg + dt.timedelta(days=day_count - 1)
    end_weekday = to_jalali(last_greg).weekday()
    grid_end = last_greg + dt.timedelta(days=FRIDAY_WEEKDAY - end_weekday)

    weeks, week, day = [], [], grid_start
    while day <= grid_end:
        j = to_jalali(day)
        week.append({
            "gregorian": day,
            "jalali_day": to_persian_digits(j.day),
            "in_month": j.year == year and j.month == month,
            "is_holiday": j.weekday() == FRIDAY_WEEKDAY,
        })
        if len(week) == 7:
            weeks.append(week)
            week = []
        day += dt.timedelta(days=1)
    return weeks


def prev_month(year: int, month: int) -> tuple[int, int]:
    return _add_jalali_month(year, month, -1)


def next_month(year: int, month: int) -> tuple[int, int]:
    return _add_jalali_month(year, month, 1)
