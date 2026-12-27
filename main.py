#!/usr/bin/env python3
"""Sales list builder: normalize and deduplicate a messy company CSV.

Standard library only, fully offline. All bundled sample data is fictional.
"""
import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

FIELDS = ["company", "contact_name", "email", "phone", "postal_code",
          "address", "website", "industry"]

CORP_TOKENS = ["株式会社", "有限会社", "合同会社", "合資会社", "(株)", "（株）",
               "㈱", "Co., Ltd.", "Co.,Ltd.", "Inc.", "Ltd.", "LLC", "K.K."]


def nfkc(s):
    return unicodedata.normalize("NFKC", s or "").strip()


def normalize_company(s):
    s = re.sub(r"\s+", " ", nfkc(s))
    return s


def company_key(s):
    """Key for matching: drop corporate-form tokens, spaces, punctuation, case."""
    s = normalize_company(s)
    for tok in CORP_TOKENS:
        s = s.replace(tok, "")
    s = re.sub(r"[\s\-・.,'\"()（）]", "", s)
    return s.lower()


def normalize_email(s):
    return nfkc(s).lower()


def normalize_phone(s):
    digits = re.sub(r"\D", "", nfkc(s))
    if digits.startswith("81") and len(digits) >= 11:  # +81 -> 0
        digits = "0" + digits[2:]
    if len(digits) == 11:  # mobile / IP phone: 090-1234-5678
        return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
    if len(digits) == 10:  # landline; area-code length varies by region
        if digits[:2] in ("03", "06"):  # Tokyo / Osaka
            return f"{digits[:2]}-{digits[2:6]}-{digits[6:]}"
        if digits[:3] in ("011", "022", "025", "052", "075", "078",
                          "082", "092", "098"):  # major cities
            return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
        return f"{digits[:4]}-{digits[4:6]}-{digits[6:]}"
    return digits  # leave as-is; flagged by quality check if non-empty


def phone_valid(s):
    return bool(re.fullmatch(r"0\d{1,3}-\d{2,4}-\d{4}", s or ""))


def normalize_postal(s):
    digits = re.sub(r"\D", "", nfkc(s))
    if len(digits) == 7:
        return f"{digits[:3]}-{digits[3:]}"
    return digits


def normalize_website(s):
    s = nfkc(s).lower()
    s = re.sub(r"^https?://", "", s)
    return s.rstrip("/")


def normalize_row(row):
    return {
        "company": normalize_company(row.get("company", "")),
        "contact_name": re.sub(r"\s+", " ", nfkc(row.get("contact_name", ""))),
        "email": normalize_email(row.get("email", "")),
        "phone": normalize_phone(row.get("phone", "")),
        "postal_code": normalize_postal(row.get("postal_code", "")),
        "address": re.sub(r"\s+", " ", nfkc(row.get("address", ""))),
        "website": normalize_website(row.get("website", "")),
        "industry": nfkc(row.get("industry", "")),
    }


def dedup_keys(row):
    keys = []
    if row["email"]:
        keys.append(("email", row["email"]))
    if row["phone"] and phone_valid(row["phone"]):
        keys.append(("phone", row["phone"]))
    ck = company_key(row["company"])
    if ck and row["postal_code"]:
        keys.append(("company+postal", ck, row["postal_code"]))
    elif ck:
        keys.append(("company", ck))
    return keys


def completeness(row):
    return sum(1 for f in FIELDS if row[f])


def merge(base, extra):
    """Fill empty fields of base from extra; keep base values otherwise."""
    merged = dict(base)
    for f in FIELDS:
        if not merged[f] and extra[f]:
            merged[f] = extra[f]
    return merged


def process(rows):
    normalized = [normalize_row(r) for r in rows]
    kept, duplicates = [], []
    index = {}  # dedup key -> position in kept
    for row in normalized:
        hit = None
        for key in dedup_keys(row):
            if key in index:
                hit = index[key]
                break
        if hit is None:
            index.update({k: len(kept) for k in dedup_keys(row)})
            kept.append(row)
        else:
            duplicates.append(row)
            if completeness(row) > completeness(kept[hit]):
                kept[hit] = merge(row, kept[hit])
            else:
                kept[hit] = merge(kept[hit], row)
            index.update({k: hit for k in dedup_keys(kept[hit])})
    return normalized, kept, duplicates


def quality_report(normalized, kept, duplicates):
    total = len(normalized)
    missing = {f: sum(1 for r in kept if not r[f]) for f in FIELDS}
    invalid_phone = sum(1 for r in kept if r["phone"] and not phone_valid(r["phone"]))
    invalid_postal = sum(
        1 for r in kept if r["postal_code"]
        and not re.fullmatch(r"\d{3}-\d{4}", r["postal_code"]))
    invalid_email = sum(
        1 for r in kept if r["email"]
        and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", r["email"]))
    return {
        "input_rows": total,
        "output_rows": len(kept),
        "duplicate_rows_removed": len(duplicates),
        "duplicate_rate": round(len(duplicates) / total, 4) if total else 0.0,
        "missing_in_output": missing,
        "missing_rate_in_output": {
            f: round(missing[f] / len(kept), 4) if kept else 0.0 for f in FIELDS},
        "invalid_phone": invalid_phone,
        "invalid_postal_code": invalid_postal,
        "invalid_email": invalid_email,
        "industries": dict(Counter(r["industry"] or "(blank)" for r in kept)),
        "note": "Sample data is fictional. / サンプルデータは架空です。",
    }


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="sample/companies_dirty.csv")
    parser.add_argument("--output-dir", default="output")
    args = parser.parse_args(argv)

    with open(args.input, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    normalized, kept, duplicates = process(rows)
    report = quality_report(normalized, kept, duplicates)

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "cleaned.csv", kept)
    write_csv(out / "duplicates_removed.csv", duplicates)
    (out / "quality_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
