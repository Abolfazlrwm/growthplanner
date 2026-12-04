// Persian-first UI strings with an English fallback, mirroring the web app's
// fa/en behaviour. Every visible word comes from here — no stray literals.
export type Lang = "fa" | "en";

const STRINGS = {
  loginTitle: { fa: "ورود به حساب", en: "Sign in" },
  username: { fa: "نام کاربری", en: "Username" },
  password: { fa: "رمز عبور", en: "Password" },
  login: { fa: "ورود", en: "Sign in" },
  googleSoon: {
    fa: "ورود با گوگل — پس از ثبت Client ID فعال می‌شود",
    en: "Google sign-in — activates once the OAuth Client ID is registered",
  },
  loginFailed: { fa: "نام کاربری یا رمز اشتباه است", en: "Wrong username or password" },
  networkError: { fa: "اتصال به سرور برقرار نشد", en: "Could not reach the server" },
  today: { fa: "امروز", en: "Today" },
  taskCount: { fa: "تسک امروز", en: "tasks today" },
  emptyDay: { fa: "برای امروز تسکی ثبت نشده", en: "No tasks for today" },
  addPlaceholder: { fa: "تسک جدید…", en: "New task…" },
  add: { fa: "افزودن", en: "Add" },
  addFailed: { fa: "افزودن نشد", en: "Couldn't add the task" },
  loadFailed: { fa: "بارگذاری نشد", en: "Couldn't load tasks" },
  retry: { fa: "تلاش دوباره", en: "Retry" },
  loading: { fa: "در حال بارگذاری…", en: "Loading…" },
  logout: { fa: "خروج", en: "Sign out" },
  habits: { fa: "عادت‌ها", en: "Habits" },
  todayTab: { fa: "امروز", en: "Today" },
  habitsToday: { fa: "عادت‌های امروز", en: "Today's habits" },
  habitsOther: { fa: "دیگر عادت‌ها", en: "Other habits" },
  emptyHabits: { fa: "هنوز عادتی نساخته‌ای — از سایت اضافه کن", en: "No habits yet — add one on the web app" },
  notGenerated: { fa: "تسک امروزش هنوز ساخته نشده", en: "Today's task is not generated yet" },
} satisfies Record<string, Record<Lang, string>>;

export type StringKey = keyof typeof STRINGS;

export const t = (lang: Lang, key: StringKey): string => STRINGS[key][lang];
export const isRTL = (lang: Lang): boolean => lang === "fa";
export const otherLang = (lang: Lang): Lang => (lang === "fa" ? "en" : "fa");

/** Habit weekdays are 0=Saturday..6=Friday, matching the server's convention. */
export const WEEKDAY_LETTERS: Record<Lang, string[]> = {
  fa: ["ش", "ی", "د", "س", "چ", "پ", "ج"],
  en: ["Sa", "Su", "Mo", "Tu", "We", "Th", "Fr"],
};
