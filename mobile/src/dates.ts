// Local-calendar helpers shared by the screens. The server stores Gregorian dates
// and numbers habit weekdays 0=Saturday..6=Friday.
import type { Habit } from "./api";

/** Local-date ISO string (YYYY-MM-DD), avoiding the UTC day-shift of toISOString(). */
export function localISO(date: Date = new Date()): string {
  const shifted = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return shifted.toISOString().slice(0, 10);
}

/** JS getDay() is 0=Sunday..6=Saturday; the server uses 0=Saturday..6=Friday. */
export function persianWeekdayIndex(date: Date): number {
  return (date.getDay() + 1) % 7;
}

/** True when the habit repeats on this weekday; an empty list means every day. */
export function repeatsOnWeekday(habit: Habit, weekdayIndex: number): boolean {
  return habit.weekdays.length === 0 || habit.weekdays.includes(weekdayIndex);
}

/** The server's scheduling rule: active, started, and repeating on that weekday. */
export function habitOccursOn(habit: Habit, date: Date): boolean {
  if (!habit.active) return false;
  if (habit.starts_on && localISO(date) < habit.starts_on) return false;
  return repeatsOnWeekday(habit, persianWeekdayIndex(date));
}
