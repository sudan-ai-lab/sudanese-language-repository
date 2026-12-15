import argparse
import json
from pathlib import Path
from typing import Any

from scripts.query_entries import load_public_entries


def _sql_literal(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (list, dict)):
        escaped = json.dumps(value, ensure_ascii=False).replace("'", "''")
        return f"'{escaped}'::jsonb"
    escaped = str(value).replace("'", "''")
    return f"'{escaped}'"


def build_upsert_statements(
    entries: list[dict[str, Any]],
    table: str = "linguistic_entries",
    include_metadata: bool = False,
) -> list[str]:
    statements: list[str] = []
    for rec in entries:
        entry_id = rec.get("id")
        if not entry_id:
            continue

        known_cols = {
            "id",
            "module",
            "raw_text",
            "normalized_text",
            "language_code",
            "dialect_label",
            "region_label",
            "access_tier",
            "source_id",
            "license",
            "verification_status",
            "audio_path",
            "translation_text",
            "notes",
        }
        extra = {k: v for k, v in rec.items() if k not in known_cols}

        cols = [
            "id",
            "module",
            "raw_text",
            "normalized_text",
            "language_code",
            "dialect_label",
            "region_label",
            "access_tier",
            "source_id",
            "license",
            "verification_status",
            "audio_path",
            "translation_text",
            "notes",
        ]
        vals = [
            _sql_literal(rec.get("id")),
            _sql_literal(rec.get("module")),
            _sql_literal(rec.get("raw_text")),
            _sql_literal(rec.get("normalized_text")),
            _sql_literal(rec.get("language_code", "apd")),
            _sql_literal(rec.get("dialect_label")),
            _sql_literal(rec.get("region_label")),
            _sql_literal(rec.get("access_tier", "public")),
            _sql_literal(rec.get("source_id", "slr-seed-01")),
            _sql_literal(rec.get("license", "CC-BY-SA-4.0")),
            _sql_literal(rec.get("verification_status", "unverified")),
            _sql_literal(rec.get("audio_path")),
            _sql_literal(rec.get("translation_text")),
            _sql_literal(rec.get("notes")),
        ]

        if include_metadata:
            cols.append("metadata")
            vals.append(_sql_literal(extra))

        update_cols = [c for c in cols if c != "id"]
        update_clause = ", ".join(f"{c} = EXCLUDED.{c}" for c in update_cols)
        sql = (
            f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(vals)}) "
            f"ON CONFLICT (id) DO UPDATE SET {update_clause};"
        )
        statements.append(sql)
    return statements


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate SQL upsert statements from public SLR JSONL files")
    parser.add_argument("--data-dir", default=Path("data/public"), type=Path)
    parser.add_argument("--table", default="linguistic_entries")
    parser.add_argument("--include-metadata", action="store_true", help="Include extra fields as JSONB metadata column")
    parser.add_argument("--output", default=None, type=Path, help="Optional .sql output file")
    args = parser.parse_args()

    entries = load_public_entries(args.data_dir)
    stmts = build_upsert_statements(entries, table=args.table, include_metadata=args.include_metadata)
    script_body = "BEGIN;\n" + "\n".join(stmts) + "\nCOMMIT;\n"

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(script_body, encoding="utf-8")
        print(f"Wrote {len(stmts)} upsert statements to {args.output}")
    else:
        print(script_body)


if __name__ == "__main__":
    main()
