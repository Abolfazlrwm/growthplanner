# اپ موبایل GrowthPlanner (Expo / React Native)

اسکلت اپ موبایل که به همان API برنامهٔ وب وصل است: ورود با نام کاربری/رمز (توکن DRF)، صفحهٔ «امروز» با افزودن و تکمیل تسک، کشیدن برای تازه‌سازی، فارسی/انگلیسی با RTL و پوستهٔ روشن/تاریک خودکار.

## پیش‌نیازها

- Node.js نسخهٔ ۱۸ یا بالاتر
- گوشی با اپلیکیشن **Expo Go** (اندروید/iOS) برای تست سریع — یا شبیه‌ساز

## اجرا

```bash
cd mobile
npm install

# آدرس API؛ پیش‌فرض همان سایت تولیدی است:
export EXPO_PUBLIC_API_URL="https://growthplanner-kappa.vercel.app"

npx expo start
```

QR کد را با Expo Go اسکن کن (اندروید) یا با دکمهٔ کنسول روی شبیه‌ساز باز کن. اگر روی همان شبکهٔ محلی Django اجرا می‌کنی:

```bash
EXPO_PUBLIC_API_URL="http://192.168.x.x:8000" npx expo start
```

بررسی تایپ‌ها: `npm run typecheck`

صفحه‌ها تسک‌های امروز را با `GET /api/tasks/?date=<امروز>` می‌گیرند (سرور رخداد عادت‌های امروز را هم می‌سازد). پاسخ `401` (توکن منقضی، باطل یا تغییر رمز) کاربر را به صفحهٔ ورود برمی‌گرداند و «خروج» توکن را روی سرور هم باطل می‌کند. جزئیات API در `docs/API.md`.

## ساخت خروجی (APK / نصب روی گوشی)

نیازمند یک حساب رایگان [expo.dev](https://expo.dev) است:

```bash
npm install -g eas-cli
eas login
eas build:configure          # projectId را در app.json می‌نویسد
eas build -p android --profile preview   # خروجی APK قابل نصب
```

## نقشهٔ راه

- ورود با گوگل: کد و صفحهٔ دکمه از قبل آماده است (فعلاً غیرفعال با پیام راهنما)؛ به محض ثبت OAuth Client ID با `expo-auth-session` وصل می‌شود.
- صفحه‌های هدف‌ها، عادت‌ها و دفتر روزانه از `/api/goals/`، `/api/habits/` و `/api/notes/` (همه در `/api/docs/` مستندند).
- اعلان‌های موبایل با `expo-notifications` پس از فعال‌شدن کارهای زمان‌بندی‌شده.

## ساختار

```
mobile/
├── App.tsx                    # دروازهٔ احراز هویت + تم
├── index.ts                   # ثبت root و فعال‌سازی RTL
├── src/
│   ├── api.ts                 # کلاینت تایپ‌دار DRF (توکن، تسک‌ها، عادت‌ها)
│   ├── config.ts              # آدرس API از EXPO_PUBLIC_API_URL
│   ├── dates.ts               # تاریخ محلی و قاعدهٔ زمان‌بندی عادت (همسان با سرور)
│   ├── i18n.ts                # رشته‌های fa/en
│   ├── store.ts               # ذخیرهٔ توکن و زبان (AsyncStorage)
│   ├── theme.ts               # رنگ‌های روشن/تاریک
│   └── screens/
│       ├── LoginScreen.tsx
│       ├── TodayScreen.tsx
│       └── HabitsScreen.tsx   # تب عادت‌ها با نوار روز هفته و تکمیل تسک امروز
```
