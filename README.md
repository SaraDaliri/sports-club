# سامانه مدیریت باشگاه ورزشی

پروژه پایانی مینی‌کمپ پایتون: یک سامانه ترمینالی برای مدیریت باشگاه ورزشی با سه نقش مدیر، مربی و عضو.

## امکانات

### مدیر
- مدیریت کاربران (افزودن، ویرایش، فعال/غیرفعال کردن، مشاهده و خروجی `users.txt`)
- مدیریت سالن‌ها (افزودن، ویرایش، فعال/غیرفعال کردن، مشاهده)
- مدیریت کلاس‌های گروهی (ایجاد، ویرایش، فعال/غیرفعال کردن، مشاهده)
- مدیریت اشتراک‌ها و پرداخت‌ها (ثبت اشتراک، مشاهده پرداخت‌ها و وضعیت اشتراک اعضا)
- گزارش‌ها (تعداد اعضای فعال، مربیان فعال، کلاس‌های فعال، درآمد کل و گزارش‌های پیشرفته)

### مربی
- مشاهده کلاس‌های اختصاصی خود به همراه اعضای ثبت‌نام‌شده
- مدیریت برنامه تمرینی اعضای کلاس‌های خود (افزودن و ویرایش حرکت‌ها)

### عضو
- مشاهده پروفایل و وضعیت اشتراک
- کیف پول مستقل: مشاهده موجودی، شارژ با `Bank.py`، مشاهده تراکنش‌های ذخیره‌شده در فایل `txt` و پرداخت/تمدید اشتراک
- مشاهده کلاس‌های فعال، ثبت‌نام، انصراف از ثبت‌نام (با حفظ سابقه)
- مشاهده برنامه تمرینی

### موارد امتیازی
- دکوراتور `@log_action` برای ثبت فعالیت‌های مهم در `data/logs.txt`
- Generatorها برای پیمایش اعضای فعال، کلاس‌های یک مربی و اعضای یک کلاس
- خروجی `users.txt` شامل اطلاعات همه کاربران باشگاه
- گزارش‌های پیشرفته: تعداد ثبت‌نام هر کلاس، درآمد به تفکیک نوع اشتراک، پرتعدادترین کلاس

## ساختار پروژه

```
sports-club/
├── Bank.py
├── main.py
├── club/
│   ├── __init__.py
│   ├── cli.py
│   ├── dates.py
│   ├── decorators.py
│   ├── exceptions.py
│   ├── models.py
│   ├── seed.py
│   ├── services.py
│   ├── storage.py
│   ├── system.py
│   └── validators.py
├── tests/
│   ├── __init__.py
│   ├── test_dates.py
│   ├── test_services.py
│   └── test_validators.py
├── .gitignore
└── README.md
```

## اجرا

پیش‌نیاز: Python 3.10 یا بالاتر. پروژه فقط از کتابخانه استاندارد پایتون استفاده می‌کند.

```bash
python main.py
```

در اولین اجرا پوشه `data/` به همراه داده‌های نمونه ساخته می‌شود. این پوشه در `.gitignore` قرار دارد و با حذف آن، داده‌های نمونه از نو ساخته می‌شوند.

### حساب‌های نمونه

| نقش | نام | نام کاربری | رمز عبور | وضعیت |
| --- | --- | --- | --- | --- |
| مدیر | Club Manager | `admin` | `Admin@123` | فعال |
| مربی | Ali Rezaei | `coach_ali` | `Coach@123` | فعال |
| مربی | Sara Mohammadi | `coach_sara` | `Coach@456` | فعال |
| عضو | Reza Karimi | `reza` | `Member@123` | فعال، اشتراک فعال، کیف پول ۱٬۲۰۰٬۰۰۰ |
| عضو | Mina Ahmadi | `mina` | `Member@456` | اشتراک منقضی‌شده، کیف پول ۳۰۰٬۰۰۰ |
| عضو | Omid Hosseini | `omid` | `Member@789` | غیرفعال |

### داده‌های نمونه

- سالن‌ها: `Fitness Hall` (ظرفیت ۳۰، فعال)، `Yoga Studio` (ظرفیت ۱۵، فعال)، `Old Hall` (ظرفیت ۱۰، غیرفعال)
- کلاس‌ها: `Morning Yoga` (فعال)، `General Fitness` (فعال)، `CrossFit Basics` (غیرفعال)
- انواع اشتراک: یک ماهه ۵۰۰٬۰۰۰، سه ماهه ۱٬۳۵۰٬۰۰۰، شش ماهه ۲٬۴۰۰٬۰۰۰ تومان
- کارت نمونه برای شارژ کیف پول: شماره `6037991234567890`، ماه `12`، سال `1405`، رمز کارت `123456`، CVV2 `123`

## قوانین اعتبارسنجی

- رمز عبور: حداقل یک حرف انگلیسی، یک عدد و یکی از `@` یا `&`
- ایمیل: وجود `@` و دامنه معتبر دارای `.`
- نام کاربری: یکتا و شامل حروف انگلیسی، عدد و زیرخط (۳ تا ۲۰ کاراکتر)
- سالن غیرفعال برای ایجاد یا تغییر کلاس قابل انتخاب نیست
- مربی غیرفعال برای ایجاد یا تغییر کلاس قابل انتخاب نیست
- کلاس غیرفعال یا تکمیل‌شده قابل ثبت‌نام نیست و ثبت‌نام نیازمند اشتراک فعال است
- ظرفیت کلاس از ظرفیت سالن بیشتر نمی‌شود و از تعداد ثبت‌نام‌های فعال کمتر نمی‌شود
- اعتبار کارت از طریق `Bank.py` بررسی می‌شود

## نمودار جریان (Flowchart)

```mermaid
flowchart TD
    A([Start]) --> B[Main Menu]
    B -->|1| C[Manager Login]
    B -->|2| D[Coach Login]
    B -->|3| E[Member Login]
    B -->|4| Z([Exit])
    C -->|valid and active| F[Manager Panel]
    C -->|invalid / back| B
    F --> G[Manage Users]
    F --> H[Manage Halls]
    F --> I[Manage Classes]
    F --> J[Subscriptions and Payments]
    F --> K[Reports]
    F -->|Logout| B
    G --> G1[Add / Edit / Toggle / View Users]
    H --> H1[Add / Edit / Toggle / View Halls]
    I --> I1[Create / Edit / Toggle / View Classes]
    J --> J1[Register Subscription / View Payments / Member Statuses]
    K --> K1[Overview and Advanced Reports]
    D -->|valid and active| L[Coach Panel]
    D -->|invalid / back| B
    L --> M[My Classes]
    L --> N[Training Plans]
    N --> N1[Select Own Class and Enrolled Member]
    N1 --> N2[Add / Edit Exercises]
    L -->|Logout| B
    E -->|valid and active| O[Member Panel]
    E -->|invalid / back| B
    O --> P[Profile and Subscription Status]
    O --> Q[Wallet]
    Q --> Q1[Balance / Charge via Bank.py / Transactions]
    Q --> Q2[Pay or Renew Subscription]
    O --> R[Classes]
    R --> R1[View / Enroll / Cancel Enrollment]
    O --> S[Training Plan]
    O -->|Logout| B
```

## ذخیره‌سازی داده‌ها

- `data/users.json`، `halls.json`، `classes.json`، `enrollments.json`، `subscriptions.json`، `wallets.json`، `plans.json`
- `data/transactions/<username>.txt`: تراکنش‌های کیف پول هر عضو شامل نوع تراکنش، مبلغ، تاریخ، توضیح و شماره پیگیری
- `data/users.txt`: خروجی لیست کاربران هنگام انتخاب «View users»
- `data/logs.txt`: فعالیت‌های مهم ثبت‌شده توسط `@log_action`

## تست‌ها

```bash
python -m unittest discover -s tests -t . -v
```
