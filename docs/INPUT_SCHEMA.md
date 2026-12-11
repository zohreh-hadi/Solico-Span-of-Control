# Input schema | طرح ورودی

فایل باید `.xlsx` باشد و نام دو شیت دقیقاً `Span_Manager` و `Org_Headcount` باشد. ردیف اول هر شیت باید headerهای زیر را داشته باشد؛ نام ستون‌ها حساس به حروف کوچک/بزرگ هستند.

## `Span_Manager`
`manager_position_id` (unique key), `org_unit`, `dim_1`, `dim_2`, `dim_3`, `job`, `position_level`, `manager_employee_count`, `manager_position_count`, `standard_min`, `standard_max`

هر ردیف یک پست مدیریتی است. شمارش‌ها non-negative و حدود استاندارد numeric هستند؛ حداقل نباید از حداکثر بیشتر باشد.

## `Org_Headcount`
`org_unit`, `dim_1`, `dim_2`, `dim_3`, `employee_count`, `position_count`, `leadership_employee_count`, `leadership_position_count`

هر ردیف یک واحد سازمانی است و کل denominator نسبت‌ها از همین شیت می‌آید. کلید پیشنهادی واقعی: کد یکتای واحد سازمانی؛ در این template برای خوانایی `org_unit` استفاده شده و باید در منبع واقعی unique باشد.

## اتصال از Power BI Desktop
از منبع واقعی، دو aggregate خروجی بسازید: یکی در grain پست مدیریتی برای span و دیگری در grain واحد سازمانی برای headcount. نام و نوع ستون‌ها را مطابق این فایل تنظیم کنید، workbook را export کنید، سپس مقادیر خلاصه، median/mean، حدود standard و فیلترها را با DAX داخل Power BI مقایسه کنید. تا پس از این تطبیق، نتیجه را parity یا گزارش رسمی تلقی نکنید.

فایل خام Power BI الزاماً با این schema منطبق نیست؛ اگر مدل از Power Query برای ساخت یا تغییر نام/تجمیع ستون‌ها استفاده می‌کند، همان تبدیل‌ها باید پیش از ورود به این برنامه اعمال شوند. برنامه این مراحل را استنتاج یا بازسازی نمی‌کند.
