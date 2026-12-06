"""Content of /privacy/: what this software stores and sends, kept next to the code it describes.

Every statement must match the implementation; update it together with the feature.
"""
SECTIONS = (
    {
        "id": "stored",
        "title": ("چه چیزی ذخیره می‌شود", "What is stored"),
        "items": (
            ("حساب: نام کاربری، رمز عبور به‌صورت هش‌شده، و در صورت تمایل نام و ایمیل.",
             "Account: username, a hashed password, and optionally your name and email."),
            ("برنامه‌ات: هدف‌ها، نقطه‌های عطف، تسک‌ها و زیرتسک‌ها، عادت‌ها، برچسب‌ها، جلسه‌های تمرکز، دفتر روزانه و اعلان‌ها.",
             "Your plan: goals, milestones, tasks and subtasks, habits, labels, focus sessions, journal entries and notifications."),
            ("گفت‌وگوهای همراه هوشمند، فقط اگر از آن استفاده کنی.",
             "Assistant conversations, only if you use the assistant."),
            ("همهٔ این داده‌ها به حساب تو محدودند؛ هیچ کاربر دیگری آن‌ها را نمی‌بیند.",
             "All of it is scoped to your account; no other user can see it."),
        ),
    },
    {
        "id": "cookies",
        "title": ("کوکی‌ها و ردیابی", "Cookies and tracking"),
        "items": (
            ("کوکی نشست و CSRF برای ورود و امنیت فرم‌ها، و کوکی زبان و رنگ‌بندی برای ظاهر برنامه. حالت روشن/تاریک در حافظهٔ مرورگر می‌ماند.",
             "A session and a CSRF cookie for signing in and form security, and language and palette cookies for the interface. "
             "Light/dark mode stays in your browser's storage."),
            ("هیچ ابزار تحلیل، تبلیغ یا ردیاب شخص ثالثی وجود ندارد. فونت‌ها و اسکریپت‌ها از همین سرور بارگذاری می‌شوند.",
             "There are no analytics, ads or third-party trackers. Fonts and scripts are served from this server."),
        ),
    },
    {
        "id": "assistant",
        "title": ("همراه هوشمند", "The assistant"),
        "items": (
            ("پیام‌هایت از سرور به سرویس مدل زبانی که اپراتور این نسخه تنظیم کرده فرستاده می‌شود؛ مرورگرت مستقیماً با آن سرویس حرف نمی‌زند.",
             "Your messages go from this server to the language-model provider the operator configured; "
             "your browser never talks to that provider."),
            ("خلاصهٔ برنامه (تا ۴۰ تسک باز، ۸ هدف فعال و آمار هفت روز اخیر) فقط وقتی فرستاده می‌شود که گزینه‌اش را تیک بزنی. دفتر روزانه هرگز فرستاده نمی‌شود.",
             "A plan summary (up to 40 open tasks, 8 active goals and last week's numbers) is sent only when you tick that box. "
             "Your journal is never sent."),
            ("پیشنهادها فقط با تأیید خودت به تسک تبدیل می‌شوند.",
             "Suggestions become tasks only after you confirm them."),
        ),
    },
    {
        "id": "email",
        "title": ("ایمیل", "Email"),
        "items": (
            ("ایمیل فقط به نشانی‌ای فرستاده می‌شود که مالکیتش را تأیید کرده‌ای: پیوند بازیابی رمز، یادآورها و خلاصهٔ هفتگی.",
             "Email only goes to an address you confirmed: password reset links, reminders and the weekly digest."),
            ("ایمیل اعلان‌ها و خلاصهٔ هفتگی را می‌توانی در تنظیمات خاموش کنی.",
             "You can turn notification email and the weekly digest off in settings."),
        ),
    },
    {
        "id": "sharing",
        "title": ("پیوندها و دسترسی برنامه‌ها", "Links and app access"),
        "items": (
            ("پیوند اشتراک تقویم عنوان و زمان تسک‌ها را به هر کسی که آن را داشته باشد نشان می‌دهد؛ هر وقت بخواهی می‌توانی پیوند تازه بسازی یا باطلش کنی.",
             "The calendar subscription link shows task titles and times to anyone who has it; "
             "you can replace or revoke it at any time."),
            ("توکن اپ موبایل پس از مدتی منقضی می‌شود، با تغییر رمز باطل می‌شود و خروج از اپ آن را روی سرور هم باطل می‌کند.",
             "Mobile app tokens expire, stop working when your password changes, and signing out revokes them on the server."),
        ),
    },
    {
        "id": "control",
        "title": ("کنترل داده‌ها با توست", "You stay in control"),
        "items": (
            ("از تنظیمات می‌توانی همهٔ داده‌هایت را در قالب JSON بگیری و همان فایل را دوباره وارد کنی.",
             "From settings you can download all your data as JSON and import that file again."),
            ("حذف حساب، با تأیید رمز عبور، حساب و همهٔ داده‌های وابسته به آن را برای همیشه پاک می‌کند.",
             "Deleting your account, after confirming your password, permanently removes it and everything attached to it."),
        ),
    },
)


def localized(lang):
    index = 1 if lang == "en" else 0
    return [
        {"id": section["id"], "title": section["title"][index], "items": [item[index] for item in section["items"]]}
        for section in SECTIONS
    ]
