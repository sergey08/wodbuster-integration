"""Fail if EN/ES translation keys differ or code uses missing keys."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = ROOT / "custom_components" / "wodbuster"


def keys(data, prefix=""):
    found = set()
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            found |= keys(value, path)
        else:
            found.add(path)
    return found


def main():
    en = json.loads((BASE / "translations/en.json").read_text(encoding="utf-8"))
    es = json.loads((BASE / "translations/es.json").read_text(encoding="utf-8"))
    strings = json.loads((BASE / "strings.json").read_text(encoding="utf-8"))
    problems = []
    if keys(en) != keys(es):
        problems.append(f"EN/ES key mismatch: {sorted(keys(en) ^ keys(es))}")
    if keys(en) != keys(strings):
        problems.append("strings.json differs from translations/en.json")
    # Every translation_key / error key used in code must exist in EN.
    code = "\n".join(p.read_text(encoding="utf-8")
                     for p in BASE.glob("*.py"))
    for key in re.findall(r'_attr_translation_key\s*=\s*"([^"]+)"', code):
        if not any(k.startswith("entity.") and k.endswith(f".{key}.name")
                   for k in keys(en)):
            problems.append(f"missing entity translation: {key}")
    for key in re.findall(r'errors\[[^\]]+\]\s*=\s*"([a-z_]+)"', code):
        if f"config.error.{key}" not in keys(en):
            problems.append(f"missing error translation: {key}")
    # Card i18n dictionaries must carry the same keys.
    card = (BASE / "www/wodbuster-card.js").read_text(encoding="utf-8")
    dicts = {}
    for lang in ("en", "es"):
        match = re.search(rf"{lang}:\s*\{{(.*?)\n  \}}", card, re.S)
        dicts[lang] = set(re.findall(r"(?m)^\s{4}(\w+):", match.group(1))) if match else set()
    if dicts["en"] != dicts["es"] or not dicts["en"]:
        problems.append(f"card i18n mismatch: {sorted(dicts['en'] ^ dicts['es'])}")
    if problems:
        print("\n".join(problems))
        return 1
    print(f"translations OK ({len(keys(en))} keys, card {len(dicts['en'])} keys)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
