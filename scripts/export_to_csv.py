import argparse
import csv
import json
from pathlib import Path


def collect_jsonl_records(public_dir: Path) -> list[dict]:
    records = []
    if not public_dir.exists():
        return records
    for path in sorted(public_dir.rglob("*.jsonl")):
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                row.setdefault("_source_file", str(path.relative_to(public_dir.parent)))
                records.append(row)
    return records


def export_records_to_csv(records: list[dict], output_csv: Path) -> int:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = []
    seen = set()
    for row in records:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)
    if not fieldnames:
        fieldnames = ["id", "module", "raw_text", "translation_text", "language_code", "region_label", "license"]

    with output_csv.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in records:
            writer.writerow({k: ("" if v is None else v) for k, v in row.items()})
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export data/public JSONL files to CSV")
    parser.add_argument("--public-dir", type=Path, default=Path("data/public"))
    parser.add_argument("--output", type=Path, default=Path("data/slr_public_dataset.csv"))
    args = parser.parse_args()

    records = collect_jsonl_records(args.public_dir)
    count = export_records_to_csv(records, args.output)
    print(f"Exported {count} records to {args.output}")


if __name__ == "__main__":
    main()
