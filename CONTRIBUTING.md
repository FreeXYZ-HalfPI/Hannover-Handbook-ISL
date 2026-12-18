# Contributing · راهنمای مشارکت

Thank you for helping new students in Hannover! Short version in English, full rules in Persian below.

- **New to GitHub?** Follow the illustrated step-by-step guide: [handbook/07-resources/64-github-guide.md](handbook/07-resources/64-github-guide.md)
- **Small fix** (a number, a deadline, a broken link): open the page on GitHub, click ✏️ *Edit*, and propose the change as a pull request. Add the official source and today's access date.
- **Not sure / no time to edit?** Open an [issue](https://github.com/FreeXYZ-HalfPI/Hannover-Handbook-ISL/issues/new/choose) and describe the problem.
- **Become a reviewer:** compare a page with the official sources and put your name on it in [REVIEWERS.md](REVIEWERS.md) (Persian: «بازبین شوید» in the issue forms).
- **Where to help most:** see the goals and open work in [ROADMAP.md](ROADMAP.md) (and issues labelled `needs-verification`).
- **Rules:** [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for everyone, [COMMENTS.md](COMMENTS.md) for the website comment box (public under your GitHub name; it loads only after a click).
- **Comment box on the website:** under *۷. تجربه دانشجویان (غیررسمی)* every page of the [website](https://freexyz-halfpi.github.io/Hannover-Handbook-ISL/) has a comment box (utterances). Comments are stored as issue comments in this repository (label `💬 comments`). It needs the [utterances app](https://github.com/apps/utterances) installed on the repository; the box itself is added by `tools/mkdocs_hooks.py` and `handbook/assets/comments.js`.
- **New page:** copy [TEMPLATE.md](TEMPLATE.md) into the right section folder and add it to that section's `README.md` and to [handbook/README.md](handbook/README.md).

---

<div dir="rtl">

## قواعد نگارش

1. **قالب ثابت:** هر صفحه موضوعی همین بخش‌ها را دارد: ۱. هدف · ۲. چه کسی به آن نیاز دارد؟ · ۳. مراحل انجام کار · ۴. مدارک و هزینه‌ها (با ستون الزامی یا احتمالی) · ۵. نهاد مسئول (نام رسمی، نشانی، راه تماس) · ۶. منابع و پیوندهای رسمی · ۷. تجربه دانشجویان (غیررسمی). نمونه: [TEMPLATE.md](TEMPLATE.md).
2. **منبع برای هر ادعا:** هر عدد، مهلت، هزینه یا قاعده باید کنار خودش پیوند منبع داشته باشد. اولویت منابع:
   - دانشگاه لایبنیتس هانوفر — [uni-hannover.de](https://www.uni-hannover.de/)
   - شهر و منطقه هانوفر — [hannover.de](https://www.hannover.de/) و hannover.gov.de
   - متن قانون — [gesetze-im-internet.de](https://www.gesetze-im-internet.de/aktuell.html)
   - پورتال رسمی دولت آلمان — [make-it-in-germany.com](https://www.make-it-in-germany.com/en/)
   - نهاد مسئول (Studentenwerk، AStA، BZSt، سفارت آلمان و …)
   - منابع دیگر فقط با برچسب «منبع غیررسمی».
3. **تاریخ دسترسی:** هر منبع در جدول بخش ۶ صفحه با «تاریخ دسترسی» (به شکل `YYYY-MM-DD`) و «نتیجه بررسی» ثبت می‌شود: `✅ باز شد` یا `❌ ...` با توضیح. اگر پیوندی را بررسی کردید، تاریخ آن را به‌روز کنید.
4. **نشانه‌ها:** ⚠️ یعنی اطلاعات نیازمند تأیید یا تکمیل است؛ ℹ️ یعنی نکته عمومی. هشدارهای مهم (مثلاً «مشاوره حقوقی نیست») در کادر `> [!WARNING]` و تاریخ بررسی در کادر `> [!TIP]` بالای صفحه می‌آیند.
5. **تجربه شخصی** را از اطلاعات رسمی جدا نگه دارید و فقط در بخش ۷ با تاریخ بنویسید. اطلاعات شخصی (شماره پاسپورت، نشانی دقیق و …) ننویسید.
6. **زبان:** فارسی معیار با نیم‌فاصله درست؛ اصطلاح آلمانی در اولین کاربرد داخل پرانتز؛ نام انجمن همه‌جا: «انجمن دانشجویان ایرانی دانشگاه لایبنیتس هانوفر (ISL)»، به آلمانی Iranische Studierendenvereinigung der Leibniz Universität Hannover (ISL) و به انگلیسی Iranian Student Association of Leibniz University Hannover (ISL).
7. **لحن انسانی:** طوری بنویسید که برای یک دوست تازه‌وارد توضیح می‌دهید: جمله‌های کوتاه، فعل روشن، بدون اصطلاح اداری بی‌دلیل. اول بگویید «چه کار کنم»، بعد «چرا».
8. **پیوند به صفحه‌های دیگر** با مسیر نسبی، مثلاً `[۱۰. اجازه اقامت](../01-arriving-in-hannover/10-residence-permit.md)`.

## بررسی و ساخت PDF

```bash
bash tools/check_links.sh          # وضعیت همه پیوندهای بیرونی
python3 tools/build_pdf.py         # ساخت pdf/ISL-Handbook-Living-in-Hannover.pdf (در Git ثبت نمی‌شود؛ PDF هر نسخه در Releases است)
python3 tools/disclaimer.py        # به‌روزرسانی سلب مسئولیت و تاریخ آخرین به‌روزرسانی بالای هر صفحه
python3 tools/build_search.py      # ساخت دوباره نمایه جست‌وجو (search/search-index.js) برای هر دو کتابچه
```

برخی سایت‌ها (مثلاً make-it-in-germany.com و LinkedIn) درخواست خودکار را مسدود می‌کنند؛ این پیوندها را در مرورگر باز کنید.

### وب‌سایت و کارهای خودکار (GitHub Actions)

- **وب‌سایت:** با هر تغییر در شاخه `main`، کتابچه از روی همین فایل‌های `handbook/` به وب‌سایت [freexyz-halfpi.github.io/Hannover-Handbook-ISL](https://freexyz-halfpi.github.io/Hannover-Handbook-ISL/) تبدیل و منتشر می‌شود. در هر Pull Request هم سایت ساخته می‌شود و اگر پیوند درونی خراب باشد، بررسی ناموفق می‌شود. پیش‌نمایش روی رایانه خودتان: `pip install -r requirements-site.txt` و سپس `mkdocs serve`.
- **بررسی پیوندها:** هر دوشنبه همه پیوندهای بیرونی بررسی می‌شوند و پیوندهای خراب در یک Issue با برچسب `links` فهرست می‌شوند.
- **PDF هر نسخه:** با انتشار هر Release، PDF همان نسخه ساخته و به Release پیوست می‌شود.

صفحه‌ها را همچنان به همان شکل Markdown گیت‌هاب بنویسید؛ تبدیل برای وب‌سایت در `tools/mkdocs_hooks.py` انجام می‌شود.

## بازبینی

مقررات اقامت، بیمه، مالیات و کار زود تغییر می‌کنند. هر صفحه را دست‌کم هر ترم یک بار بازبینی کنید و «تاریخ آخرین بررسی» را در کادر بالای صفحه به‌روز کنید.

</div>

## سلب مسئولیت و فهرست تغییرات

بالای هر صفحه جعبه سلب مسئولیت را `tools/disclaimer.py` می‌سازد (بین `<!-- disclaimer:start -->` و `<!-- disclaimer:end -->`)؛ آن را دستی ویرایش نکنید. پس از هر تغییر مهم یک خط به [CHANGELOG.md](CHANGELOG.md) اضافه کنید.

## «تازه‌ها» در صفحه اصلی

کارت‌های «این روزها حواستان باشد» در صفحه اصلی وب‌سایت از پوشه [handbook/news](handbook/news/README.md) می‌آیند: برای هر خبر یک فایل Markdown که بالای آن مشخصات خبر است و زیر آن **ترجمه فارسی وفادار** متن رسمی (بدون افزودن یا حدس؛ واژه‌های کلیدی آلمانی در پرانتز). وب‌سایت از هر فایل یک صفحه خبر می‌سازد. فقط خبری اضافه کنید که روی زندگی دانشجو اثر دارد (مهلت‌ها، هزینه‌ها، اداره‌ها، حمل‌ونقل، مسکن) و منبع رسمی آن را خودتان خوانده‌اید. هر خبر باید `until` داشته باشد: پس از آن روز از صفحه اصلی کنار می‌رود و صفحه‌اش با برچسب «قدیمی» می‌ماند. راهنمای فیلدها پایین همان README است.

## مجوز مشارکت‌ها

با فرستادن Issue یا Pull Request می‌پذیرید که مشارکت شما با همان مجوز کپی‌لفت این مخزن (**GNU GPL نسخه ۳ یا بالاتر**) منتشر شود. فقط متنی بفرستید که خودتان نوشته‌اید یا اجازه انتشار آزادش را دارید؛ از سایت‌های دیگر متن کپی نکنید، خلاصه بنویسید و منبع را پیوند دهید.

## نسخه‌گذاری (Semantic Versioning 2.0.0)

شماره نسخه‌ها از [Semantic Versioning](https://semver.org) پیروی می‌کند: `vMAJOR.MINOR.PATCH`. با هر نسخه این عددها را زیاد کنید:

1. **MAJOR (عدد اول)** — تغییر ناسازگار: ساختار تازه کتابچه (حذف یا شماره‌گذاری دوباره بخش‌ها و صفحه‌ها) یا تغییر مجوز؛
2. **MINOR (عدد دوم)** — افزودن امکان تازه به‌صورت سازگار: صفحه یا بخش تازه، یا ویژگی تازه وب‌سایت (مثل صفحه‌های خبر یا جست‌وجوی تازه)؛
3. **PATCH (عدد سوم)** — اصلاح سازگار: درست کردن واقعیت، مبلغ یا مهلت، پیوند خراب و غلط تایپی.

پیش از انتشار می‌توان برچسب پیش‌انتشار مثل `v1.4.0-rc.1` گذاشت. کتابچه فارسی و انگلیسی شماره نسخه یکسان دارند. نسخه فعلی در README («Current version») و در عنوان تازه‌ترین بخش [CHANGELOG](CHANGELOG.md) نوشته می‌شود؛ خط «Latest release» آخرین انتشار منتشرشده را نشان می‌دهد.

## Cutting a release (maintainers)

1. Update the CHANGELOG and run `python3 tools/build_pdf.py`.
2. Create a **draft** release with the PDF attached, then publish it:
   `gh release create vX.Y.Z --draft --target main --notes-file NOTES.md pdf/<name>.pdf`, then publish the draft on GitHub.
   (Immutable releases cannot receive files after publishing, and a tag name used by one can never be reused.)
3. The links on the website and in the README use `releases/latest/download/<name>.pdf`; it can take a few minutes until GitHub serves the new file.
