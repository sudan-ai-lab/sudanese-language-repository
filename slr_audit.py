import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ALLOWED_ERA = {"archaic", "heritage", "transitional", "modern", "unknown"}
ALLOWED_STATUS = {"obsolete", "rare", "declining", "active", "regional_active"}
HERITAGE_META_KEYS = ("era", "usage_status", "origin", "regions", "modern_equivalents", "era_confidence")


def norm(text: str) -> str:
    text = re.sub(r"[\u064B-\u065F\u0670]", "", str(text or ""))
    text = re.sub(r"[إأآا]", "ا", text).replace("ى", "ي").replace("ة", "ه")
    return " ".join(text.split()).strip().lower()


def is_non_empty_list(val) -> bool:
    return isinstance(val, list) and any(str(x or "").strip() for x in val)


for path in sorted(Path("data/public").glob("*.jsonl")):
    keys = Counter()
    samples = []
    era_counts = Counter()
    status_counts = Counter()
    invalid_era = []
    invalid_status = []
    heritage_warnings = []
    norm_items = defaultdict(list)
    total_rows = 0
    parse_errors = 0

    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except Exception:
                parse_errors += 1
                continue

            if not isinstance(item, dict):
                continue

            total_rows += 1
            keys.update(item.keys())
            if len(samples) < 2:
                samples.append(item)

            term = item.get("term") or item.get("word") or ""
            key_norm = norm(term)
            if key_norm:
                norm_items[key_norm].append((line_no, item.get("id", ""), str(term)))

            has_heritage_meta = any(k in item for k in HERITAGE_META_KEYS)
            if has_heritage_meta:
                era = item.get("era")
                if era in ALLOWED_ERA:
                    era_counts[era] += 1
                else:
                    invalid_era.append((line_no, item.get("id", ""), era))

                status = item.get("usage_status")
                if status in ALLOWED_STATUS:
                    status_counts[status] += 1
                else:
                    invalid_status.append((line_no, item.get("id", ""), status))

                missing = []
                if not str(item.get("example") or "").strip():
                    missing.append("example")
                if not is_non_empty_list(item.get("modern_equivalents")):
                    missing.append("modern_equivalents")
                if missing:
                    heritage_warnings.append((line_no, item.get("id", ""), str(term), missing))

    duplicates = {k: v for k, v in norm_items.items() if len(v) > 1}

    print("\n" + "=" * 50)
    print("FILE:", path.name)
    print(f"ROWS: {total_rows} | UNIQUE_NORM: {len(norm_items)} | DUP_GROUPS: {len(duplicates)} | PARSE_ERRORS: {parse_errors}")
    print("FIELDS:", dict(keys))
    print("ERA_COUNTS:", dict(era_counts))
    print("USAGE_STATUS_COUNTS:", dict(status_counts))

    if invalid_era:
        print(f"INVALID_ERA ({len(invalid_era)}):", invalid_era[:5])
    if invalid_status:
        print(f"INVALID_STATUS ({len(invalid_status)}):", invalid_status[:5])
    if heritage_warnings:
        print(f"HERITAGE_WARNINGS ({len(heritage_warnings)}):", heritage_warnings[:10])
    if duplicates:
        sample_dups = list(duplicates.items())[:5]
        print("DUP_SAMPLES:", [(k, [x[1] or x[2] for x in v]) for k, v in sample_dups])
