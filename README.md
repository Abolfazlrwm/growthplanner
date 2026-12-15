# GrowthPlanner

<p align="center"><img src="assets/banner.png" alt="GrowthPlanner" width="100%"></p>

<p align="center">
<a href="https://github.com/Abolfazlrwm/growthplanner/actions"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Abolfazlrwm/growthplanner/ci.yml?branch=main&label=CI&labelColor=1a1b26"></a>
<a href="https://github.com/Abolfazlrwm/growthplanner/releases"><img alt="Release" src="https://img.shields.io/github/v/release/Abolfazlrwm/growthplanner?labelColor=1a1b26&color=2f6d5f"></a>
<a href="https://growthplanner-kappa.vercel.app"><img alt="Live demo" src="https://img.shields.io/badge/Live_demo-Vercel-000000?labelColor=1a1b26"></a>
<img alt="Django 5.2" src="https://img.shields.io/badge/Django-5.2_LTS-092E20?logo=django&labelColor=1a1b26">
<a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/License-MIT-3fb950?labelColor=1a1b26"></a>
</p>

<p align="center"><b>برنامه‌ریز روزانهٔ فارسی که هدف‌های بزرگ را به قدم‌های کوچک روزانه وصل می‌کند.</b><br>
تقویم شمسی، راست‌به‌چپ کامل، فارسی و انگلیسی — بدون فرانت‌اند جداگانه و بدون build step.</p>

<p align="center"><a href="README.en.md">English</a> · <a href="docs/API.md">API</a> · <a href="CHANGELOG.md">تغییرات</a> · <a href="CONTRIBUTING.md">مشارکت</a></p>

<p align="center"><img src="docs/screenshots/today.png" alt="صفحهٔ امروز" width="92%"></p>

## چرا GrowthPlanner

- **ساخته‌شده برای فارسی، نه ترجمه‌شده به فارسی.** تاریخ شمسی در همه‌جا، هفتهٔ شنبه‌محور، ارقام فارسی، تحلیل جملهٔ فارسی و چیدمان راست‌به‌چپ؛ نسخهٔ انگلیسی با تقویم میلادی و هفتهٔ دوشنبه‌محور.
- **بدون وابستگی به سرویس بیرونی.** فونت و اسکریپت‌ها از خود سرور بارگذاری می‌شوند؛ جایی که CDNها کند یا فیلترند هم برنامه کامل کار می‌کند.
- **داده مال کاربر است.** خروجی و ورود JSON، حذف کامل حساب، بدون ابزار تحلیل و ردیاب شخص ثالث.
- **سبک و قابل اعتماد.** Django + HTMX، بیش از ۵۵۰ تست خودکار، CSP سخت‌گیرانه و استقرار با یک دستور.

**یک نمونهٔ قابل تکرار:** اگر امروز ۲۰ مارس ۲۰۲۶ باشد، عبارت
«فردا ساعت ۹ گزارش را بنویس برای ۴۵ دقیقه #کار اولویت بالا» برای ۲۱ مارس از ساعت
۹:۰۰ تا ۹:۴۵ ساخته می‌شود؛ عنوان «گزارش را بنویس»، برچسب «کار» و اولویت بالا است.
اگر فقط روز هفته را بنویسید، پیش‌نمایش را برای تأیید تاریخ ببینید.
[تست‌های تاریخ و عبارت فارسی](apps/tasks/test_smart_features.py) · [منطق پردازش](apps/tasks/natural_language.py)

## امکانات

| بخش | امکانات |
|---|---|
| امروز | حلقهٔ پیشرفت، زنجیرهٔ روزهای پیاپی، عملکرد هفت روز، دقیقه‌های تمرکز، کار بعدی، مرور شبانه با انتقال/ثبت دلیل/حذف |
| تسک | اولویت، ساعت شروع/پایان، برچسب خصوصی، زیرتسک، جستجو، برد صفحه‌بندی‌شده با فیلتر، تکثیر و جابه‌جایی |
| افزودن با یک جمله | «فردا ساعت ۹ مطالعه برای ۳۰ دقیقه #یادگیری با اولویت بالا» — تحلیل قاعده‌محور و آفلاین، با پیش‌نمایش قابل اصلاح |
| هدف و عادت | نقطه‌های عطف تاریخ‌دار، تکرار روزانه/هفتگی، زنجیره و رکورد، نقشهٔ ۱۲ هفتهٔ اخیر |
| تقویم | ماه، هفته با کشیدن و رهاکردن، خط زمان روز، فید اشتراک iCalendar با پیوند قابل ابطال |
| تمرکز و گزارش | تایمر پومودورو متصل به تسک، نقشهٔ فعالیت، نشان‌ها، میانگین حال‌وهوا |
| همراه هوشمند | برنامه‌ریزی روز، شکستن هدف و مرور هفته با هر سرویس سازگار با OpenAI؛ پیشنهادها فقط با تأیید تو تسک می‌شوند |
| اعلان و ایمیل | مرکز اعلان، یادآور روزانه، خلاصهٔ هفتگی اختیاری، صف ایمیل با تلاش مجدد |
| حساب | تأیید مالکیت ایمیل، بازیابی رمز، خروجی و ورود JSON، حذف حساب با تأیید رمز |
| تجربه | پالت فرمان `Ctrl/⌘+K`، میانبرهای صفحه‌کلید، حالت روشن/تاریک/خودکار، هشت پالت رنگ، PWA قابل نصب |
| موبایل | اپ Expo (`mobile/`) با ورود توکنی، صفحهٔ امروز و تب عادت‌ها |

<p align="center">
<img src="docs/screenshots/week.png" alt="برنامهٔ هفتگی" width="64%">
<img src="docs/screenshots/mobile.png" alt="نسخهٔ موبایل" width="31%">
</p>

## شروع سریع

```bash
git clone https://github.com/Abolfazlrwm/growthplanner.git && cd growthplanner
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # یک SECRET_KEY تصادفی بگذار
python manage.py migrate
python manage.py seed_demo                             # یک حساب نمونه با دو ماه داده؛ رمز چاپ می‌شود
python manage.py runserver
```

بدون `DATABASE_URL` از SQLite محلی استفاده می‌شود. با Docker و PostgreSQL: `docker compose up` و سپس `http://localhost:8000`.

## پیکربندی

همهٔ تنظیمات از متغیرهای محیطی خوانده می‌شوند (نمونه در [`.env.example`](.env.example)).

| متغیر | پیش‌فرض | کاربرد |
|---|---|---|
| `SECRET_KEY` | — | الزامی |
| `DEBUG` | `False` | فقط برای توسعه `True` |
| `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` | localhost | دامنهٔ واقعی در تولید |
| `DATABASE_URL` | SQLite محلی | PostgreSQL یا MySQL |
| `PUBLIC_ORIGIN` | — | نشانی عمومی برای پیوندهای ایمیل، canonical و sitemap |
| `EMAIL_HOST`، `EMAIL_HOST_USER`، `EMAIL_HOST_PASSWORD`، `EMAIL_PORT`، `EMAIL_USE_TLS`/`EMAIL_USE_SSL`، `DEFAULT_FROM_EMAIL` | کنسول | SMTP برای تأیید ایمیل، بازیابی رمز و اعلان‌ها |
| `AI_API_URL`، `AI_API_KEY`، `AI_MODEL` | — | سرویس سازگار با OpenAI برای همراه هوشمند |
| `TRUSTED_CLIENT_IP_HEADER` | — | پشت پراکسی‌ای که هدر IP را بازنویسی می‌کند (Vercel: `HTTP_X_REAL_IP`) |
| `AUTH_RATE_LIMIT` / `AUTH_ACCOUNT_FAILURE_LIMIT` | `30` / `10` | سقف تلاش ورود در هر نشانی (۵ دقیقه) و خطای ورود هر حساب (۱۵ دقیقه) |
| `RATE_LIMIT_CACHE_URL` | جدول پایگاه‌داده | شمارنده‌های مشترک؛ Redis هم پشتیبانی می‌شود |
| `API_TOKEN_TTL_DAYS` | `90` | عمر توکن اپ موبایل؛ `0` یعنی بدون انقضا |
| `CRON_SECRET_ALT` | — | توکن اجرای دستی `/jobs/run/` |
| `PRIVACY_CONTACT_EMAIL` | — | نشانی تماس در صفحهٔ حریم خصوصی |
| `FRAME_ANCESTORS` / `SESSION_COOKIE_SAMESITE` | `'self'` / `Lax` | فقط برای embed در پوستهٔ امن |

## استقرار

```bash
python manage.py migrate --noinput        # یک‌بار در هر انتشار؛ جدول cache هم ساخته می‌شود
python manage.py collectstatic --noinput  # در Docker هنگام build انجام می‌شود
sh entrypoint.sh                          # gunicorn روی PORT یا 3000
```

- **Docker:** ایمیج با کاربر غیر root اجرا می‌شود و static را بدون نیاز به کلید یا دیتابیس می‌سازد.
- **Vercel:** `vercel.json` هنگام build مهاجرت‌ها را اجرا می‌کند و cron روزانهٔ `/jobs/run/` را زمان‌بندی می‌کند. `TRUSTED_CLIENT_IP_HEADER=HTTP_X_REAL_IP` را تنظیم کن تا محدودیت ورود برای هر کاربر جدا حساب شود.
- **کارهای زمان‌بندی‌شده:** `queue_reminders`، `queue_digest` و `send_notifications` همه idempotent هستند؛ از Vercel Cron، GitHub Actions (`.github/workflows/cron.yml`) یا cron سرور اجرا می‌شوند.

## امنیت و حریم خصوصی

- CSP سخت‌گیرانه با nonce برای هر درخواست، بدون `unsafe-eval` و بدون منبع شخص ثالث؛ `Permissions-Policy` و HSTS در تولید.
- محدودیت ورود مشترک بین همهٔ workerها، به‌تفکیک نشانی و به‌تفکیک حساب (فقط تلاش‌های ناموفق).
- توکن API با انقضا، ابطال (`POST /api/token/revoke/`) و باطل‌شدن خودکار با تغییر رمز.
- پیوند بازیابی رمز و ایمیل اعلان فقط به نشانی تأییدشده.
- همهٔ داده‌ها به حساب کاربر محدودند؛ شناسهٔ حساب دیگر دقیقاً مثل شناسهٔ ناموجود رفتار می‌کند.
- هر پاسخ `X-Request-ID` دارد و صفحهٔ خطای ۵۰۰ کد پیگیری نشان می‌دهد.

شرح کامل آنچه ذخیره و ارسال می‌شود در صفحهٔ `/privacy/` برنامه آمده است. گزارش آسیب‌پذیری: [SECURITY.md](SECURITY.md).

## API و اپ موبایل

API مالکیتی برای هدف، تسک، عادت و یادداشت با احراز هویت توکنی؛ مستندات تعاملی در `/api/docs/` و مرجع کامل در [docs/API.md](docs/API.md). اپ Expo در `mobile/` به همین API وصل است ([راهنما](mobile/README.md)).

## تست و کیفیت

```bash
pip install -r requirements-dev.txt
python manage.py test --noinput
ruff check .
pip-audit -r requirements.txt
python manage.py spectacular --validate --fail-on-warn --file /tmp/openapi.yml
```

CI روی هر PR: ruff، `pip-audit`، بررسی migration، اعتبارسنجی کامل schema، همهٔ تست‌ها با گزارش coverage، collectstatic در حالت تولید و Docker build؛ و برای موبایل TypeScript، `npm audit` و ساخت باندل اندروید.

## ساختار

```text
apps/accounts/       حساب، تأیید ایمیل، توکن API، خروجی و ورود داده
apps/core/           داشبورد، تمرکز، گزارش، امنیت، محدودیت ورود، ترجمه، حریم خصوصی
apps/tasks/          تسک، زیرتسک، برچسب، تحلیل جمله، برد و API
apps/goals/          هدف و نقطهٔ عطف
apps/habits/         عادت و ساخت رخدادها
apps/journal/        دفتر روزانه و حال‌وهوا
apps/calendar_view/  تقویم ماه/هفته/روز و فید iCalendar
apps/assistant/      همراه هوشمند و پیشنهادهای قابل تأیید
apps/notifications/  مرکز اعلان، صف ایمیل و تنظیمات ارسال
utils/               تاریخ شمسی/میلادی و ورودی‌های امن
mobile/              اپ Expo / React Native
```

## مجوز

[MIT](LICENSE) — فونت Vazirmatn با مجوز SIL OFL و HTMX با مجوز 0BSD در `static/` همراه پروژه منتشر می‌شوند.
