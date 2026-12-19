import json
from pathlib import Path
from collections import Counter

for path in sorted(Path("data/public").glob("*.jsonl")):
    keys = Counter()
    samples = []

    with path.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                if isinstance(item, dict):
                    keys.update(item.keys())
                    if len(samples) < 2:
                        samples.append(item)
            except Exception:
                continue

    print("\n" + "=" * 50)
    print("FILE:", path.name)
    print("FIELDS:", dict(keys))

    for i, sample in enumerate(samples, 1):
        print(f"\nSAMPLE {i}:")
        print(json.dumps(sample, ensure_ascii=False, indent=2))

for filename in [
    ".gitignore",
    ".github/workflows/ci.yml"
]:
    print("\n===== " + filename + " =====")
    print(Path(filename).read_text(encoding="utf-8"))
