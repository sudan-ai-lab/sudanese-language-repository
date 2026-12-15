# دليل المساهمة في مستودع اللغة السودانية (SLR)

نرحب بمساهمات الباحثين والمطورين والمتحدثين باللهجات السودانية لإثراء المستودع. لضمان جودة البيانات وتوافقها مع أدوات المعالجة، يُرجى اتباع الضوابط التالية عند إضافة أو تعديل السجلات.

## 1. ضوابط التدوين الإملائي للهجة السودانية (apd)

* **الحقل raw_text:** يُكتب النص كما يُنطق في السياق السوداني الطبيعي مع إمكانية إضافة التشكيل التوضيحي عند اللزوم (مثل: حَبَّابَك، جَبَنَة).
* **الحقل normalized_text:** يُترك لأداة process_entries.py لتوليده تلقائياً (حيث تزيل التشكيل والتطويل وتوحد أشكال الألف والتاء المربوطة)، أو يُطابق مخرجاتها بدقة.
* **الترجمة (translation_text):** يُفضّل إضافة ترجمة إنجليزية دقيقة توضح المعنى الثقافي أو السياقي للمفردة أو المثل.

## 2. الوحدات اللغوية ومستويات الوصول

* **الوحدات المدعومة (module):**
  * lexicon: المفردات والتعابير الاصطلاحية.
  * corpus: الجمل والحوارات والأمثال والنصوص الكاملة.
* **مستويات الوصول (access_tier):**
  * public: متاح للتصدير العام والبحث المفتوح.
  * restricted / private: بيانات مقيدة لا تُصدَّر إلى مجلد data/public/.
* **حالة التحقق (verification_status):**
  * unverified: سجل جديد بانتظار المراجعة.
  * community_reviewed: تم التحقق منه من قِبل مساهم أو أكثر.
  * expert_verified: معتمد من مختص لغوي.

## 3. خطوات إرسال مساهمة (Pull Request)

1. أنشئ فرعاً جديداً من main عبر الأمر: git checkout -b feat/add-sudanese-entries
2. أضف السجلات الجديدة إلى ملف أولي بصيغة JSONL مع استخدام معرّفات فريدة (slr-lex-XXXX أو slr-corp-XXXX).
3. شغّل خط المعالجة والتصدير مع ضبط PYTHONPATH=. قبل كل أمر:
   - PYTHONPATH=. python3 scripts/process_entries.py --input data/raw_new_entries.jsonl --output data/processed_new_entries.jsonl
   - PYTHONPATH=. python3 scripts/export_public_splits.py --input data/processed_new_entries.jsonl --output-dir data/public
   - PYTHONPATH=. python3 scripts/import_to_postgres.py --data-dir data/public --output data/upsert_entries.sql
4. تأكد من نجاح جميع اختبارات الوحدة عبر: PYTHONPATH=. python3 -m unittest discover -s tests -v
5. ارفع الفرع وافتح Pull Request موضحاً مصدر البيانات والمنطقة اللهجية (region_label).
