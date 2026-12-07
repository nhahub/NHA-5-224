# EGX Collection - سكريبتات تجميع الداتا

الفكرة: كل سكريبت بيسحب داتا واحدة ويحفظها في فولدر data/ بصيغة CSV بترميز utf-8-sig (بتتفتح في Excel عادي).
مفيش تنضيف غير: شيل الصف المكرر بالكامل (exact duplicate). باقي التنضيف بتعمليه انتي في مرحلة الكلينينج.

## التشغيل
1. `pip install -r requirements.txt`
2. (مرة واحدة) حطي ملف الاسعار القديم اللي عندك (compressed_data.csv.gz) في data/ باسم EGX_Daily_Raw.csv.gz
   وملف المؤشرات اللي طلع معاكي EGX_Indices_Raw.csv في data/ - عشان التاريخ القديم ما يضيعش (TradingView بيدي اخر 5000 شمعة بس).
3. `python run_collect_all.py`  (او خطوة واحدة: `python run_collect_all.py 03`)

| # | السكريبت | بيسحب ايه | المصدر | الملف الناتج |
|---|---|---|---|---|
| 01 | 01_get_tickers.py | قائمة الاسهم | TradingView search (TradeGlob) | egx_tickers.csv |
| 02 | 02_get_company_master.py | الشركات والقطاعات | TradingView scanner | EGX_Company_Master.csv |
| 03 | 03_download_prices.py | الاسعار اليومية | TradingView (TradeGlob) | EGX_Daily_Raw.csv |
| 04 | 04_download_indices.py | EGX30 / EGX70 EWI / EGX100 EWI | TradingView (TradeGlob) | EGX_Indices_Raw.csv |
| 05 | 05_download_dividends.py | التوزيعات | FoudaLens | FoudaLens_EGX_Corporate_Actions.csv |
| 06 | 06_download_financials.py | قائمة الدخل / الميزانية / التدفقات | Leviathan API | Fact_Income_Statement / Fact_Balance_Sheet / Fact_Cash_Flow |
| 07 | 07_verify_collection.py | فحص فني (لا يعدل داتا) | - | Collection_Check_Report.csv + Company_Coverage_Matrix.csv |

## الفحص الفني (07) بيتأكد من
- نفس الشركات في كل الملفات (master / tickers / prices / dividends / IS / BS / CF) ويطلّع اللي ناقص.
- العملة (EGP فقط؟ ويطلّع الخطوط الدولارية).
- نفس تاريخ النهاية للاسعار والمؤشرات، والاسهم المقصوصة عند 5000 شمعة، والاسهم الموقوفة.
- حد صفوف Excel (1,048,576): لو الاسعار عدّت 1,000,000 صف بيعمل كمان ملفات EGX_Daily_Raw_part1/2... تتفتح في Excel.
- ملاحظة الوحدات المعروفة في قائمة الدخل (EBIT / الضريبة / صافي الدخل بالمليون وباقي الاعمدة بالوحدة).

## ما لم يُجرَّب
السكريبتات اتجربت على سيرفر وهمي بيقلّد المصادر (شغالة منطقيا) لكن ماتجربتش على TradingView/FoudaLens/Leviathan الحقيقيين.
- 05: لو صفحة FoudaLens بتتحمّل بجافاسكربت، الجداول مش هتظهر وهيطلع PAGE_OK_NO_STRUCTURED_TABLE لكل الشركات.
- 06: Leviathan على استضافة مجانية بتنام. السكريبت بيعيد المحاولة وبيحفظ كاش، لو وقع شغليه تاني.
- 03/04: بيجرب 10000 شمعة وبيرجع لـ 5000 لو المكتبة رفضت.
