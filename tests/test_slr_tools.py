import json
import tempfile
import unittest
from pathlib import Path

from scripts.export_public_splits import split_by_module
from scripts.import_to_postgres import build_upsert_statements
from scripts.process_entries import normalize_arabic_text, process_file
from scripts.query_entries import load_public_entries, search_entries
from scripts.stats_entries import compute_stats


class TestSLRTools(unittest.TestCase):
    def test_normalization_and_processing(self):
        lines = [
            '{"id":"t1","module":"lexicon","raw_text":"حَبَّابَك","language_code":"apd","access_tier":"public","source_id":"s1","license":"CC-BY-SA-4.0","verification_status":"unverified"}',
            '{"id":"t2","module":"lexicon","raw_text":"حبابك","language_code":"apd","access_tier":"public","source_id":"s1","license":"CC-BY-SA-4.0","verification_status":"unverified"}',
            '{"id":"t3","module":"bad_module","raw_text":"اختبار","language_code":"apd","access_tier":"public","source_id":"s1","license":"CC-BY-SA-4.0","verification_status":"unverified"}'
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            in_path = Path(tmpdir) / "in.jsonl"
            out_path = Path(tmpdir) / "out.jsonl"
            in_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

            stats = process_file(in_path, out_path)
            self.assertEqual(stats, {"total": 3, "accepted": 1, "invalid": 1, "duplicates": 1})
            self.assertEqual(normalize_arabic_text("الزَّول"), "الزول")

            summary = compute_stats(out_path)
            self.assertEqual(summary["total_records"], 1)
            self.assertEqual(summary["by_module"], {"lexicon": 1})

    def test_split_by_module_only_exports_public_entries(self):
        records = [
            {
                "id": "p1",
                "module": "lexicon",
                "raw_text": "حِلَّة",
                "normalized_text": "حله",
                "language_code": "apd",
                "access_tier": "public",
                "source_id": "s1",
                "license": "CC-BY-SA-4.0",
                "verification_status": "community_reviewed",
            },
            {
                "id": "p2",
                "module": "corpus",
                "raw_text": "جملة عامة",
                "normalized_text": "جمله عامه",
                "language_code": "apd",
                "access_tier": "public",
                "source_id": "s1",
                "license": "CC-BY-SA-4.0",
                "verification_status": "community_reviewed",
            },
            {
                "id": "r1",
                "module": "lexicon",
                "raw_text": "سجل مقيد",
                "normalized_text": "سجل مقيد",
                "language_code": "apd",
                "access_tier": "restricted",
                "source_id": "s1",
                "license": "CC-BY-SA-4.0",
                "verification_status": "unverified",
            },
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            cleaned_path = Path(tmpdir) / "cleaned.jsonl"
            out_dir = Path(tmpdir) / "public_out"
            cleaned_path.write_text(
                "\n".join(json.dumps(rec, ensure_ascii=False) for rec in records) + "\n",
                encoding="utf-8",
            )

            counts = split_by_module(cleaned_path, out_dir)
            self.assertEqual(counts, {"corpus": 1, "lexicon": 1})
            self.assertTrue((out_dir / "lexicon.jsonl").exists())
            self.assertTrue((out_dir / "corpus.jsonl").exists())
            self.assertIn("p1", (out_dir / "lexicon.jsonl").read_text(encoding="utf-8"))
            self.assertNotIn("r1", (out_dir / "lexicon.jsonl").read_text(encoding="utf-8"))

    def test_load_public_entries_deduplicates_and_search_entries(self):
        rec_public_1 = {
            "id": "e1",
            "module": "lexicon",
            "raw_text": "حَبَّابَك",
            "normalized_text": "حبابك",
            "dialect_label": "sudanese_arabic",
            "translation_text": "Welcome",
            "access_tier": "public",
        }
        rec_public_2 = {
            "id": "e2",
            "module": "corpus",
            "raw_text": "الزول طيب",
            "normalized_text": "الزول طيب",
            "dialect_label": "sudanese_arabic",
            "translation_text": "The person is kind",
            "access_tier": "public",
        }
        rec_restricted = {
            "id": "e3",
            "module": "lexicon",
            "raw_text": "سجل خاص",
            "normalized_text": "سجل خاص",
            "dialect_label": "sudanese_arabic",
            "access_tier": "restricted",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            file_a = data_dir / "a.jsonl"
            file_b = data_dir / "b.jsonl"
            file_a.write_text(
                "\n".join(json.dumps(r, ensure_ascii=False) for r in [rec_public_1, rec_restricted]) + "\n",
                encoding="utf-8",
            )
            file_b.write_text(
                "\n".join(json.dumps(r, ensure_ascii=False) for r in [rec_public_1, rec_public_2]) + "\n",
                encoding="utf-8",
            )

            loaded = load_public_entries(data_dir)
            self.assertEqual([item["id"] for item in loaded], ["e1", "e2"])

            by_query = search_entries(loaded, q="الزول")
            self.assertEqual([item["id"] for item in by_query], ["e2"])

            by_module_and_limit = search_entries(loaded, module="lexicon", limit=1)
            self.assertEqual(len(by_module_and_limit), 1)
            self.assertEqual(by_module_and_limit[0]["id"], "e1")

    def test_build_upsert_statements(self):
        entries = [
            {
                "id": "s-sql-1",
                "module": "lexicon",
                "raw_text": "ما بأس",
                "normalized_text": "ما باس",
                "translation_text": "It's okay",
                "access_tier": "public",
                "pos": "phrase",
            }
        ]
        stmts = build_upsert_statements(entries, table="linguistic_entries", include_metadata=True)
        self.assertEqual(len(stmts), 1)
        self.assertIn("INSERT INTO linguistic_entries", stmts[0])
        self.assertIn("ON CONFLICT (id) DO UPDATE SET", stmts[0])
        self.assertIn("'{\"pos\": \"phrase\"}'::jsonb", stmts[0])


    def test_export_to_csv(self):
        from scripts.export_to_csv import collect_jsonl_records, export_records_to_csv
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            pub = tmp / "public"
            pub.mkdir()
            (pub / "sample.jsonl").write_text(
                "{\"id\":\"csv-1\",\"module\":\"lexicon\",\"raw_text\":\"حَبَّابَك\",\"translation_text\":\"Welcome\",\"language_code\":\"apd\"}\n",
                encoding="utf-8",
            )
            out_csv = tmp / "out.csv"
            recs = collect_jsonl_records(pub)
            count = export_records_to_csv(recs, out_csv)
            self.assertEqual(count, 1)
            self.assertTrue(out_csv.exists())
            content = out_csv.read_text(encoding="utf-8-sig")
            self.assertIn("حَبَّابَك", content)


if __name__ == "__main__":
    unittest.main()
