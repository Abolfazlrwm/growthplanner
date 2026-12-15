"""Display helpers that follow the active UI language.

Persian UI  -> Jalali dates, weeks start on Saturday, Friday is the weekend.
English UI  -> Gregorian dates, weeks start on Monday, Saturday/Sunday are the weekend.

The stored data never changes (the database keeps Gregorian dates); only how it is shown and
where a "week" begins.
"""
import datetime as dt

from django.utils import timezone, translation

from .jalali import JALALI_MONTHS, JALALI_WEEKDAYS, format_jalali, to_jalali, to_persian_digits

EN_MONTHS = ("January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December")
EN_MONTHS_SHORT = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
EN_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")  # date.weekday()
EN_WEEKDAYS_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def is_english() -> bool:
    return (translation.get_language() or "fa").split("-")[0].lower() == "en"


def _local_day(value: dt.date) -> dt.date:
    """Use the active timezone before dropping the time from a template value."""
    if not isinstance(value, dt.datetime):
        return value
    return timezone.localdate(value) if timezone.is_aware(value) else value.date()


def _jalali(day: dt.date):
    """The Jalali date, or None when `day` cannot be represented in that calendar.

    Writes are validated to the planner's Jalali 1300-1599 span; this keeps rows stored
    before that validation existed (e.g. 9999-12-31) rendering instead of raising.
    """
    try:
        return to_jalali(day)
    except (ValueError, OverflowError):
        return None


def jalali_weekday(day: dt.date) -> int:
    """Saturday-first weekday (0=Saturday ... 6=Friday), derived without a calendar conversion."""
    day = _local_day(day)
    return (day.weekday() + 2) % 7


def week_offset(day: dt.date) -> int:
    """Days since the first day of `day`'s week (Saturday in Persian, Monday in English)."""
    day = _local_day(day)
    return day.weekday() if is_english() else jalali_weekday(day)


def week_start(day: dt.date) -> dt.date:
    day = _local_day(day)
    return day - dt.timedelta(days=week_offset(day))


def is_weekend(day: dt.date) -> bool:
    day = _local_day(day)
    return day.weekday() in (5, 6) if is_english() else day.weekday() == 4  # Friday


def weekday_name(day: dt.date) -> str:
    day = _local_day(day)
    return EN_WEEKDAYS[day.weekday()] if is_english() else JALALI_WEEKDAYS[jalali_weekday(day)]


def day_number(day: dt.date) -> str:
    day = _local_day(day)
    j = None if is_english() else _jalali(day)
    return str(day.day) if j is None else to_persian_digits(j.day)


def month_key(day: dt.date) -> int:
    """A value that changes when the (calendar-appropriate) month changes."""
    day = _local_day(day)
    j = None if is_english() else _jalali(day)
    return day.month if j is None else j.month


def month_label(day: dt.date) -> str:
    day = _local_day(day)
    j = None if is_english() else _jalali(day)
    return EN_MONTHS_SHORT[day.month - 1] if j is None else JALALI_MONTHS[j.month - 1]


def short_date(day: dt.date) -> str:
    """'Oct 5' / '۱۳ مهر'."""
    day = _local_day(day)
    if is_english():
        return f"{EN_MONTHS_SHORT[day.month - 1]} {day.day}"
    j = _jalali(day)
    if j is None:
        return day.isoformat()
    return f"{to_persian_digits(j.day)} {JALALI_MONTHS[j.month - 1]}"


def full_date(day: dt.date, with_weekday: bool = True) -> str:
    """'Mon, Oct 5, 2026' / 'دوشنبه ۱۳ مهر ۱۴۰۵'."""
    day = _local_day(day)
    if is_english():
        text = f"{EN_MONTHS_SHORT[day.month - 1]} {day.day}, {day.year}"
        return f"{EN_WEEKDAYS_SHORT[day.weekday()]}, {text}" if with_weekday else text
    if _jalali(day) is None:
        return day.isoformat()
    return format_jalali(day, with_weekday=with_weekday)


def year_text(day: dt.date) -> str:
    day = _local_day(day)
    j = None if is_english() else _jalali(day)
    return str(day.year) if j is None else to_persian_digits(j.year)


def week_range_text(start: dt.date, end: dt.date) -> str:
    start, end = _local_day(start), _local_day(end)
    if is_english():
        return f"{short_date(start)} – {short_date(end)}, {end.year}"
    return f"{short_date(start)} تا {short_date(end)} {year_text(end)}"
