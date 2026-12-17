import json
import re
from collections import defaultdict
from pathlib import Path

PUBLIC_DIR = Path("data/public")
OUT_DIR = Path("data/processed")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_FILE = OUT_DIR / "lexical_relations.jsonl"

STOP_WORDS = {
    "في", "من", "على", "إلى", "الى", "عن", "مع", "أو", "او", "و", "ثم",
    "عند", "بين", "بعض", "كل", "غير", "دون", "ما", "لا", "هذا", "هذه",
    "ذلك", "تلك", "التي", "الذي", "كان", "يكون", "أن", "ان", "إن", "قد",
    "بعد", "قبل", "خلال", "حول", "مثل", "نحو", "أمر", "امر", "شخص", "شيء",
    "حاجة", "وصف", "الحديث", "قول", "تقال", "يقال", "يشير", "دلالة", "معنى",
}


def normalize_ar(text: str) -> str:
    text = str(text or "")
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)
    text = re.sub(r"[إأآا]", "ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")
    text = re.sub(r"[^\w\s\u0600-\u06FF]", " ", text)
    return " ".join(text.split()).strip().lower()


def extract_keywords(text: str) -> set[str]:
    norm = normalize_ar(text)
    return {
        w for w in norm.split()
        if len(w) > 2 and w not in STOP_WORDS
    }


def main():
    entries = []
    seen = set()

    for path in sorted(PUBLIC_DIR.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except Exception:
                continue
            term = str(row.get("term") or row.get("word") or "").strip()
            meaning = str(row.get("meaning") or "").strip()
            if not term or not meaning:
                continue
            key = normalize_ar(term)
            if key in seen:
                continue
            seen.add(key)

            usage = str(row.get("usage") or "").strip()
            topic = str(row.get("topic") or "عام").strip()
            keywords = extract_keywords(f"{meaning} {usage}")

            entries.append({
                "id": row.get("id", ""),
                "term": term,
                "topic": topic,
                "meaning": meaning,
                "keywords": keywords,
            })

    # بناء فهرس معكوس لتسريع حساب العلاقات دون مقارنة كل زوجين بالكامل
    inv_index = defaultdict(list)
    for idx, entry in enumerate(entries):
        for kw in entry["keywords"]:
            inv_index[kw].append(idx)

    relations_written = 0
    with OUT_FILE.open("w", encoding="utf-8") as f:
        for idx, entry in enumerate(entries):
            candidate_overlap = defaultdict(int)
            for kw in entry["keywords"]:
                for other_idx in inv_index[kw]:
                    if other_idx != idx:
                        candidate_overlap[other_idx] += 1

            scored = []
            my_len = len(entry["keywords"]) or 1
            for other_idx, shared in candidate_overlap.items():
                if shared < 2:
                    continue
                other = entries[other_idx]
                union = my_len + len(other["keywords"]) - shared
                jaccard = shared / union if union else 0.0
                if other["topic"] == entry["topic"]:
                    jaccard += 0.10
                scored.append((jaccard, other))

            scored.sort(key=lambda x: x[0], reverse=True)
            related = [
                {
                    "term": item["term"],
                    "topic": item["topic"],
                    "score": round(score, 3),
                }
                for score, item in scored[:5]
            ]

            record = {
                "id": entry["id"],
                "term": entry["term"],
                "topic": entry["topic"],
                "keywords": sorted(entry["keywords"]),
                "related": related,
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            relations_written += 1

    print(f"تم بناء شبكة العلاقات بنجاح: {relations_written} سجل في {OUT_FILE}")


if __name__ == "__main__":
    main()
