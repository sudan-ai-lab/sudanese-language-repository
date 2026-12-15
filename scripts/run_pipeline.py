import argparse
import json
from pathlib import Path

from scripts.export_public_splits import split_by_module
from scripts.import_to_postgres import build_upsert_statements
from scripts.process_entries import process_file
from scripts.query_entries import load_public_entries
from scripts.stats_entries import compute_stats


def run_all(raw_path: Path, processed_path: Path, public_dir: Path, sql_path: Path) -> dict:
    proc_stats = process_file(raw_path, processed_path)
    summary = compute_stats(processed_path)
    split_counts = split_by_module(processed_path, public_dir)

    public_entries = load_public_entries(public_dir)
    stmts = build_upsert_statements(public_entries, table="linguistic_entries")
    sql_path.parent.mkdir(parents=True, exist_ok=True)
    sql_path.write_text("BEGIN;\n" + "\n".join(stmts) + "\nCOMMIT;\n", encoding="utf-8")

    return {
        "processing": proc_stats,
        "summary_total": summary["total_records"],
        "exported_splits": split_counts,
        "total_public_unique": len(public_entries),
        "sql_statements_written": len(stmts),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full SLR data pipeline")
    parser.add_argument("--raw", default=Path("data/raw_new_entries.jsonl"), type=Path)
    parser.add_argument("--processed", default=Path("data/processed_new_entries.jsonl"), type=Path)
    parser.add_argument("--public-dir", default=Path("data/public"), type=Path)
    parser.add_argument("--sql", default=Path("data/upsert_entries.sql"), type=Path)
    args = parser.parse_args()

    report = run_all(args.raw, args.processed, args.public_dir, args.sql)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
