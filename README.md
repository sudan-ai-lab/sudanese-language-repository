> 💬 **جرّب المحادثة واستقطاب الكلمات مباشرة:** [افتح واجهة SLR التفاعلية](https://sudan-ai-lab.github.io/sudanese-language-repository/)

# Sudanese Language Repository (SLR)

مستودع بيانات وأدوات معالجة وبحث وتصدير للغة العربية السودانية (`apd`) مصمم للعمل بكفاءة باستخدام مكتبة Python القياسية دون تبعيات ثقيلة أو بناء معقّد في بيئات مثل Termux.

## هيكل المستودع

* `data/public/` — ملفات السجلات العامة بصيغة JSONL (مثل `seed_entries.jsonl` وتقسيمات الوحدات `lexicon.jsonl` و`corpus.jsonl`).
* `scripts/` — أدوات معالجة البيانات، الإحصاء، التصدير، البحث، وتوليد SQL.
* `schemas/` — مخططات قاعدة البيانات (`schemas/schema.sql`).
* `tests/` — اختبارات الوحدة (`unittest`).
* `.github/workflows/ci.yml` — سير عمل التكامل المستمر لتشغيل الاختبارات تلقائياً.

## الأدوات والاستخدام

### 1. معالجة السجلات والإحصاء والتقسيم العام

```bash
python3 scripts/process_entries.py --input data/raw_entries.jsonl --output data/processed_entries.jsonl
python3 scripts/stats_entries.py --input data/processed_entries.jsonl
python3 scripts/export_public_splits.py --input data/processed_entries.jsonl --output-dir data/public

2. البحث في السجلات العامة وتشغيل خادم محلي
​يبحث scripts/query_entries.py في ملفات *.jsonl ضمن data/public/ مع استبعاد السجلات غير العامة وإزالة التكرار حسب id:
# بحث مباشر من سطر الأوامر
python3 scripts/query_entries.py --q "حبابك"

# تصفية حسب الوحدة أو اللهجة مع تحديد الحد الأقصى
python3 scripts/query_entries.py --module lexicon --limit 10

# تشغيل خادم HTTP محلي على المنفذ 8000 (/health و /entries)
python3 scripts/query_entries.py --serve --host 127.0.0.1 --port 8000

. توليد عبارات Upsert لقاعدة بيانات PostgreSQL
​يولّد scripts/import_to_postgres.py عبارات INSERT INTO ... ON CONFLICT (id) DO UPDATE SET ... من السجلات العامة:
PYTHONPATH=. python3 scripts/import_to_postgres.py --data-dir data/public --output data/upsert_entries.sql

4. تشغيل اختبارات الوحدة
الترخيص
​البيانات العامة في هذا المستودع خاضعة لرخصة CC-BY-SA-4.0 ما لم يُنص على خلاف ذلك في السجل نفسه.

## Repository Snapshot (Auto-Synced)

- **Raw entries (`data/public/community_words.jsonl`):** 20,711 rows | **Unique normalized:** 20,662 (deduplicated; includes 224 heritage rows with `era`, `usage_status`, `origin`, `regions`, `modern_equivalents`, and `era_confidence`).
- **Audit tooling (`slr_audit.py`):** Validates JSONL schemas, `era`/`usage_status` enums, normalized duplicates, and warns on heritage rows missing `example` or `modern_equivalents`.
- **Lexical relations (`data/processed/lexical_relations.jsonl`):** 7,042 rows.
- **SFT dataset (`data/processed/`):** 27,695 total samples (24,926 `sft_train.jsonl`, 2,769 `sft_val.jsonl`).
