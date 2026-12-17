import json
import re
import sys
from collections import Counter
from pathlib import Path

DATA_FILES = sorted(Path("data/public").glob("*.jsonl"))


def normalize_ar(text: str) -> str:
    text = str(text or "")
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)  # إزالة التشكيل للمقارنة
    text = re.sub(r"[إأآا]", "ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")
    text = re.sub(r"[^\w\s\u0600-\u06FF]", " ", text)
    return " ".join(text.split()).strip().lower()


def tokenize(text: str) -> set[str]:
    norm = normalize_ar(text)
    return {w for w in norm.split() if len(w) > 1}


def load_entries() -> list[dict]:
    entries = []
    seen_terms = set()
    for path in DATA_FILES:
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
            if key in seen_terms:
                continue
            seen_terms.add(key)

            usage = str(row.get("usage") or "").strip()
            topic = str(row.get("topic") or "عام").strip()
            example = str(row.get("example") or "").strip()

            rich_text = f"{term} {meaning} {usage} {topic} {example}"
            tokens = tokenize(rich_text)
            meaning_tokens = tokenize(f"{meaning} {usage}")
            entries.append({
                "id": row.get("id", ""),
                "term": term,
                "meaning": meaning,
                "usage": usage,
                "topic": topic,
                "example": example,
                "norm_term": key,
                "tokens": tokens,
                "meaning_tokens": meaning_tokens,
            })
    return entries


def score_match(entry: dict, q_tokens: set[str], q_norm: str) -> float:
    score = 0.0
    if q_norm and q_norm in entry["norm_term"]:
        score += 5.0
    if q_norm and q_norm in normalize_ar(entry["meaning"]):
        score += 3.0
    overlap_all = len(q_tokens & entry["tokens"])
    overlap_meaning = len(q_tokens & entry["meaning_tokens"])
    score += overlap_all * 1.2 + overlap_meaning * 1.8
    return score


def find_related(target: dict, entries: list[dict], top_k: int = 5) -> list[tuple[float, dict]]:
    scored = []
    for other in entries:
        if other["norm_term"] == target["norm_term"]:
            continue
        inter = len(target["meaning_tokens"] & other["meaning_tokens"])
        union = len(target["meaning_tokens"] | other["meaning_tokens"])
        jaccard = (inter / union) if union else 0.0
        same_topic = 0.25 if target["topic"] == other["topic"] else 0.0
        total = jaccard + same_topic
        if total > 0:
            scored.append((total, other))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_k]


def main():
    if len(sys.argv) < 2:
        print('الاستخدام: python3 scripts/query_lexicon.py "كلمة أو معنى أو موقف"')
        return

    query = " ".join(sys.argv[1:]).strip()
    q_norm = normalize_ar(query)
    q_tokens = tokenize(query)
    entries = load_entries()

    matches = []
    for e in entries:
        s = score_match(e, q_tokens, q_norm)
        if s > 0:
            matches.append((s, e))

    matches.sort(key=lambda x: x[0], reverse=True)
    if not matches:
        print(f"لم أجد تطابقاً مباشراً لـ: {query}")
        return

    best_score, best = matches[0]
    print(f"=== أقرب نتيجة لـ: «{query}» ===")
    print(f"التعبير: {best['term']}  |  المجال: {best['topic']}")
    print(f"المعنى: {best['meaning']}")
    if best["usage"]:
        print(f"الاستخدام: {best['usage']}")
    if best["example"]:
        print(f"المثال: {best['example']}")

    related = find_related(best, entries, top_k=5)
    if related:
        print("\n--- تعابير قريبة في المعنى أو السياق ---")
        for rel_score, item in related:
            print(f"• {item['term']} ({item['topic']}): {item['meaning']}")

    topics = Counter(e["topic"] for _, e in matches[:25])
    print("\n--- توزيع المجالات في أبرز النتائج ---")
    for t, c in topics.most_common():
        print(f"  - {t}: {c}")


if __name__ == "__main__":
    main()
