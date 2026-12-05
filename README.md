# GrowthPlanner — یک فضای آرام برای رشد روزانه

<p align="center"><img src="assets/banner.png" alt="growthplanner banner" width="100%"></p>

[![CI](https://img.shields.io/github/actions/workflow/status/Abolfazlrwm/growthplanner/ci.yml?branch=main&label=CI&labelColor=1a1b26)](https://github.com/Abolfazlrwm/growthplanner/actions) [![Live demo](https://img.shields.io/badge/Live_demo-Vercel-000000?style=flat&labelColor=1a1b26)](https://growthplanner-kappa.vercel.app) [![Django](https://img.shields.io/badge/Django-5-092E20?style=flat&logo=django&labelColor=1a1b26)](https://www.djangoproject.com) [![License: MIT](https://img.shields.io/badge/License-MIT-3fb950?style=flat&labelColor=1a1b26)](LICENSE)

یک برنامهٔ وب فارسی/انگلیسی برای اتصال هدف‌های بزرگ به کارهای کوچک روزانه. بک‌اند Django + DRF و رابط کاربری با HTMX ساخته شده است؛ بدون فرانت‌اند جداگانه و بدون build step، و همهٔ داده‌ها به حساب هر کاربر محدودند.

<p align="center"><img src="assets/app-preview.png" alt="growthplanner app preview" width="88%"></p>

<p align="center"><img src="assets/demo.gif" alt="demo" width="100%"></p>


## امکانات

داشبورد «امروز» با عملکرد هفت روز اخیر، دقیقه‌های تمرکز، عادت‌های فعال، وضعیت روزهای هفته و پیشرفت هدف‌ها به دادهٔ واقعی حساب متصل است. نمای دسکتاپ دارای ناوبری فضای کار و نمای موبایل واکنش‌گراست. زبان فارسی با RTL و تاریخ شمسی، انگلیسی با LTR، حالت روشن/تاریک/خودکار و هشت پالت رنگ پشتیبانی می‌شوند.

مدیریت تسک شامل اولویت، موعد و ساعت، وضعیت، دلیل انجام‌نشدن، جستجو، برد فیلترشونده، برچسب خصوصی و زیرتسک قابل تکمیل است. هدف‌ها موعد، وضعیت، پیشرفت و نقاط عطف تاریخ‌دار دارند. تقویم ماه، هفته با جابه‌جایی، خط زمان روز، عادت‌ها، پومودورو، دفتر روزانه و گزارش‌ها همگی به دادهٔ واقعی وصل‌اند. پالت فرمان با `Ctrl/⌘+K` یا `/` باز می‌شود و علاوه بر صفحه‌ها، تسک‌ها، هدف‌ها و عادت‌های خودت را هم با جستجوی زنده پیدا می‌کند و مستقیم به همان روز یا همان جزئیات می‌پرد.

### افزودن با جملهٔ طبیعی

در `/tasks/smart/` بنویس:

```text
فردا ساعت ۹ مطالعه برای ۳۰ دقیقه #یادگیری با اولویت بالا
هر روز ساعت ۸ ورزش برای ۴۵ دقیقه
شنبه آینده ساعت ۱۰ جلسه پروژه #رزومه
2026-11-03 at 14:30 review portfolio for 45 minutes high priority #work
```

تحلیل **قاعده‌محور و بدون فراخوانی مدل زبانی** است؛ ارقام فارسی/عربی، تاریخ میلادی ISO و تاریخ عددی شمسی، روزهای هفته، ساعت، مدت، اولویت، هشتگ و تکرار روزانه/هفتگی را پوشش می‌دهد. نتیجه پیش از ذخیره قابل اصلاح است و هشدار ابهام باید تأیید شود؛ جملات خارج از الگو نیاز به اصلاح دستی دارند. این قابلیت تشخیص آزاد و بی‌نقص هر جمله نیست.

تکرار، یک قالب `Habit` می‌سازد و از تاریخ انتخاب‌شده شروع می‌شود. اولویت و برچسب‌ها در رخدادهای بعدی نیز حفظ می‌شوند. رخدادهای واقعی هنگام مشاهدهٔ روز/بازه به‌صورت محدود ساخته می‌شوند؛ فید تقویم رخدادهای آینده را فقط در حافظه نمایش می‌دهد. تغییر عادت، رخدادهای ناتمام آیندهٔ همان عادت را هماهنگ می‌کند؛ تاریخچه و رخدادهای تکمیل‌شده دست‌نخورده می‌مانند.

### فید اشتراک تقویم

در `/calendar/subscription/` لینک اختصاصی حساب را کپی کن. لینک به اشتراک iCalendar در تقویم‌های سازگار متصل می‌شود، نه ورود OAuth و همگام‌سازی دوطرفه با Google Calendar.

توکن تصادفی، تاریخ انقضا، ساخت لینک تازه و ابطال فوری دارد. هر دارندهٔ لینک می‌تواند عنوان تسک‌ها را بخواند؛ آن را خصوصی نگه دار. محدوده ۳۰ روز گذشته تا ۳۶۵ روز آینده و حداکثر ۱٬۰۰۰ رویداد است. زمان‌های ساعت‌دار به UTC با مبدأ تهران تبدیل می‌شوند و encoding/folding فارسی مطابق iCalendar است. خروجی دانلودی قدیمی `/tasks/export.ics` نیز حفظ شده است.

### همراه برنامه‌ریزی

در `/assistant/` برای برنامه‌ریزی روز، اولویت‌بندی، شکستن هدف و مرور هفته گفت‌وگو کن. فراخوانی مدل فقط در سرور انجام می‌شود و کلید هرگز به مرورگر نمی‌رسد. سرویس به هر endpoint سازگار با OpenAI وصل می‌شود: `AI_API_URL` و `AI_API_KEY` را تنظیم کن و `AI_MODEL` را از مدل‌های واقعاً موجودِ ارائه‌دهندهٔ خودت انتخاب کن (پیش‌فرض `gpt-4o-mini`).

فرستادن اطلاعات برنامه تنها با رضایت checkbox است: حداکثر ۴۰ تسک باز، ۸ هدف فعال و جمع‌بندی عددی هفت روز اخیر. دفتر روزانه خودکار ارسال نمی‌شود. پیشنهادها ابتدا اعتبارسنجی و ذخیرهٔ موقت می‌شوند و فقط با تأیید تو به تسک تبدیل می‌شوند. ایجاد پیشنهاد تأییدشده idempotent است؛ دستیار خودکار چیزی حذف یا ویرایش نمی‌کند. محدودیت پیش‌فرض ۱۲ درخواست در ساعت به‌ازای حساب در دیتابیس ثبت می‌شود و وقتی سرویس پاسخی قابل استفاده برنگرداند، سهمیهٔ آن درخواست برمی‌گردد. نبود سرویس، timeout و خروجی نامعتبر خطای قابل بازیابی دارند، نه پاسخ نمایشی.

### اعلان‌ها و ایمیل

مرکز اعلان‌ها در `/notifications/` با نشان تعداد خوانده‌نشده در نوار فضای کار، باز کردن با کلیک (خوانده‌شده می‌شود و به صفحهٔ مرتبط می‌رود) و دکمهٔ «علامت‌گذاری همه». زنجیره‌های عادت (۳، ۷، ۱۴، ۳۰، ۵۰، ۱۰۰ و ۳۶۵ روز)، تکمیل نقاط عطف هدف و یادآور روزانهٔ کارهای باز اعلان می‌سازند و هر رویداد با کلید تکرار فقط یک‌بار خبر می‌دهد.

ایمیل‌ها از صف با تلاش مجدد و backoff سقف‌دار ارسال می‌شوند (`python manage.py send_notifications`). یادآور روزانه با `queue_reminders`، خلاصهٔ هفتگی اختیاری با `queue_digest` و آزمایش SMTP با `check_email --to ...`. با تنظیم `EMAIL_HOST` و بدون `EMAIL_BACKEND` صریح، ارسال واقعی و بازیابی رمز خودکار فعال می‌شود؛ `EMAIL_USE_SSL` برای پورت ۴۶۵ و `EMAIL_TIMEOUT` برای پایداری اتصال است. زبان ایمیل هر کاربر با زبان رابطش همگام می‌شود و ارسال ایمیل از تنظیمات هر حساب قابل خاموش‌کردن است.

### حساب و داده

ثبت‌نام/ورود/خروج، ویرایش پروفایل، تغییر رمز، حذف حساب با تأیید رمز عبور و خروجی JSON نسخهٔ `2.0` وجود دارد. خروجی هدف، تسک، عادت، یادداشت، تمرکز، برچسب‌ها و روابط، زیرتسک، نقاط عطف و سابقهٔ دستیار را شامل می‌شود؛ رمز، کلید API و توکن فید صادر نمی‌شوند. ابزار import/restore JSON هنوز پیاده‌سازی نشده است.

**بازیابی ایمیل در انتشار بدون SMTP غیرفعال است.** backend کنسول برای توسعه است و به معنی ارسال ایمیل نیست؛ با تنظیم `EMAIL_HOST` (یا `EMAIL_BACKEND`) ارسال واقعی و بازیابی رمز فعال می‌شود. ایمیل اختیاری پروفایل هنوز تأیید مالکیت ندارد.

## فناوری و ساختار

Python 3.12 · Django 5.2 LTS · DRF · HTMX 2 · WhiteNoise · Gunicorn · jdatetime · drf-spectacular. دیتابیس MySQL، PostgreSQL و SQLite محلی پشتیبانی می‌شوند؛ انتخاب Django 5.2 سازگاری با MySQL 8.0 را حفظ می‌کند.

```text
apps/accounts/      احراز هویت، پروفایل و خروجی داده
apps/core/          داشبورد، تمرکز، گزارش، امنیت و ترجمه
apps/tasks/         تسک، زیرتسک، برچسب، تحلیل جمله و ICS
apps/goals/         هدف و نقطهٔ عطف
apps/habits/        قالب تکرار، تولید محدود و همگام‌سازی آینده
apps/journal/       دفتر و حال‌وهوا
apps/calendar_view/ تقویم و اشتراک امن iCalendar
apps/assistant/     گفتگو، سرویس مدل و پیشنهاد قابل تأیید
apps/notifications/ مرکز اعلان‌ها، صف ایمیل و تنظیمات ارسال
config/db/          backend MySQL با ALTERهای جداگانهٔ ستون و FK
config/            تنظیمات و مسیرهای وب/API
utils/             تاریخ جلالی/میلادی
static/            CSS، JavaScript، لوگو و PWA
```

## اجرای محلی

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# SECRET_KEY را در .env با یک مقدار تصادفی واقعی جایگزین کن.
python manage.py migrate
python manage.py runserver
```

آدرس محلی: `http://127.0.0.1:8000`. در نبود `DATABASE_URL`، SQLite محلی استفاده می‌شود. `.env` و دیتابیس شخصی را هرگز commit نکن.

## استقرار

Dockerfile وابستگی‌های pinned و static manifest را بدون نیاز به کلیدها و دیتابیس زمان اجرا می‌سازد و کانتینر را با کاربر غیر root اجرا می‌کند. `entrypoint.sh` روی `PORT` یا پیش‌فرض ۳۰۰۰ اجرا می‌شود. مهاجرت باید **یک بار پیش از release** اجرا شود؛ start مکرر کانتینر migration یا seed خودکار انجام نمی‌دهد.

```bash
python manage.py migrate --noinput
python manage.py collectstatic --noinput  # استقرار بدون Docker
sh entrypoint.sh
```

چک‌لیست انتشار: `SECRET_KEY` تصادفی، `DEBUG=False`، `DATABASE_URL` پایدار، `ALLOWED_HOSTS` دقیق، `CSRF_TRUSTED_ORIGINS` و HTTPS. برای canonical و تصویر اجتماعی، `PUBLIC_ORIGIN` باید دامنهٔ عمومی واقعی باشد؛ از Host داخلی پراکسی برای ساخت لینک مرورگر استفاده نمی‌شود. بازیابی ایمیل نیاز به تنظیم `EMAIL_*` دارد.

اگر برنامه را داخل یک پوستهٔ امن embed می‌کنی، `FRAME_ANCESTORS` را صریح تنظیم کن (هرگز `*` نه) و کوکی‌ها را `SESSION_COOKIE_SAMESITE=None` بگذار؛ سیاست مرورگر دربارهٔ third-party cookies ممکن است ورود در iframe را محدود کند. MySQLهای قدیمی برخی CHECK constraintها را enforce نمی‌کنند؛ فرم‌ها و serializerها همان قواعد را سمت اپلیکیشن بررسی می‌کنند، پس نوشتن مستقیم SQL یا bulk script نیز باید قواعد را رعایت کند.

### کارهای زمان‌بندی‌شده (Vercel Cron)

`vercel.json` یک cron روزانه به `/jobs/run/` دارد (۰۴:۳۰ UTC ≈ ۰۸:۰۰ تهران؛ روی پلن Hobby اجرا در بازهٔ همان ساعت انجام می‌شود). این endpoint با توکن bearer محافظت می‌شود و دو توکن می‌پذیرد: `CRON_SECRET` که Vercel هنگام استقرار cron خودش می‌سازد، و `CRON_SECRET_ALT` که اپراتور می‌تواند برای تست دستی تعیین کند. به این شکل رشتهٔ اتصال دیتابیس هرگز از Vercel خارج نمی‌شود. تست دستی:

```bash
curl -H "Authorization: Bearer <CRON_SECRET_ALT>" https://growthplanner-kappa.vercel.app/jobs/run/
```

سه دستور `queue_reminders`، `queue_digest` و `send_notifications` جدا اجرا و نتیجهٔ هرکدام در پاسخ JSON گزارش می‌شود؛ همه idempotent هستند و اجرای تکراری چیزی دوباره نمی‌فرستد. برای ارسال واقعی ایمیل، `EMAIL_HOST`، `EMAIL_HOST_USER`، `EMAIL_HOST_PASSWORD` را در متغیرهای محیطی Vercel بگذار.

مسیر جایگزین (GitHub Actions): workflow `.github/workflows/cron.yml` هم موجود است و پیش‌فرض غیرفعال؛ اگر اجرا از runnerها ترجیح داده شود، secretهای `DATABASE_URL`، `DJANGO_SECRET_KEY` و ایمیل را بساز و متغیر مخزن `CRON_ENABLED` را `true` بگذار — دیتابیس باید اتصال runnerهای Actions را بپذیرد.

## API برای فاز موبایل

مستندات احراز هویت‌شده: `/api/docs/`، schema: `/api/schema/`.

- `/api/goals/`، `/api/tasks/`، `/api/habits/`، `/api/notes/`: CRUD مالکیتی با pagination.
- `POST /api/token/`: نام کاربری و رمز؛ سپس `Authorization: Token ...`.
- پیشنهادهای دستیار فعلاً endpointهای session-based وب هستند؛ OAuth/PKCE، endpointهای کامل منابع جدید و مدیریت چرخهٔ توکن موبایل باید در فاز اپ طراحی شوند.

این نسخه **اپ بومی نیست**. PWA نصب می‌شود و آفلاین fallback امن دارد؛ ویرایش آفلاین و همگام‌سازی پس از اتصال هنوز پیاده‌سازی نشده‌اند.

### اپ موبایل (شروع‌شده)

`mobile/` اسکلت اپ Expo/React Native است که به همین API وصل است: ورود با توکن (`POST /api/token/`)، صفحهٔ «امروز» با افزودن و تکمیل تسک، تب «عادت‌ها» با نوار روزهای هفته و تکمیل تسک عادتِ امروز، فارسی/انگلیسی با RTL و پوستهٔ خودکار، و نوار تب پایین. راهنمای اجرا و ساخت APK در `mobile/README.md`؛ دکمهٔ ورود با گوگل از قبل کدنویسی شده و پس از ثبت OAuth Client ID با `expo-auth-session` فعال می‌شود. وابسته‌های npm با `overrides` روی نسخه‌های وصله‌شده قفل شده‌اند (`npm audit` صفر).

## بررسی و تست

آزمون‌ها را فقط با دیتابیس موقت اجرا کن تا به دادهٔ واقعی دست نزنند.

```bash
SECRET_KEY=test-only DEBUG=True DATABASE_URL=sqlite:////tmp/growthplanner-tests.sqlite3 \
  python manage.py test --noinput
python manage.py makemigrations --check --dry-run
python manage.py check
python manage.py spectacular --file /tmp/openapi.yml --validate
node --check static/js/assistant.js
```

CI شامل اجرای ۴۴۳ تست بک‌اند، بررسی migration drift، collectstatic در حالت تولید و Docker build است. job جداگانهٔ موبایل نیز TypeScript، `npm audit` و export باندل Android را بررسی می‌کند. Dependabot وابستگی‌های npm در `mobile/` را هفتگی بررسی می‌کند. تغییرات هر نسخه در [CHANGELOG.md](CHANGELOG.md) ثبت می‌شود.

## مرحلهٔ بعد، نه ادعای امکانات فعلی

اولویت‌های بعدی برای محصول عمومی بزرگ: تأیید مالکیت ایمیل، throttling مشترک پایدار ورود در چند replica، سیاست حریم خصوصی/شرایط استفاده، مشاهده‌پذیری و backup/restore آزمایش‌شده، pagination برد بسیار بزرگ، استثناهای تکرار، یادآوری Push و صف کار زمان‌بندی‌شدهٔ مدیریت‌شده، و سپس API موبایل و اپ بومی با OAuth. ابزارهای اجتماعی، پرداخت و همکاری تیمی فعلاً وجود ندارند.
