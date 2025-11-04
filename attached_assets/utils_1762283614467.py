# scripts/utils.py
import os
import re
import io
import json
import unicodedata
from datetime import datetime
from collections import Counter
import pandas as pd

# Basic Unicode normalization
def normalize_unicode(text):
    return unicodedata.normalize("NFKC", text)

# Emoji and symbol removal via Unicode categories and ranges
EMOJI_PATTERN = re.compile(
    "[" 
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F680-\U0001F6FF"  # transport & map
    "\U0001F1E0-\U0001F1FF"  # flags
    "\U00002700-\U000027BF"  # dingbats
    "\U0001F900-\U0001F9FF"  # supplemental symbols
    "\U00002600-\U000026FF"  # misc symbols
    "]+", flags=re.UNICODE)

# General punctuation for removal; language-specific kept elsewhere
PUNCT_PATTERN = re.compile(r"[^\w\s\u1200-\u137F\u2D80-\u2DDF]")  # allow Ge'ez and Latin word chars

def strip_emojis(text):
    return EMOJI_PATTERN.sub("", text)

def strip_punct(text):
    # Keep Ethiopic (Amharic) and Latin for Oromo; remove other punctuation
    return PUNCT_PATTERN.sub(" ", text)

def tokenize_lower(text):
    # Simple whitespace tokenizer
    return " ".join(tok for tok in text.lower().split() if tok)

def remove_duplicates_and_empty(lines):
    seen = set()
    out = []
    for line in lines:
        l = line.strip()
        if not l:
            continue
        if l in seen:
            continue
        seen.add(l)
        out.append(l)
    return out

def allowed_file(filename, allowed_exts):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_exts

def ensure_dirs(paths):
    for p in paths:
        os.makedirs(p, exist_ok=True)

def write_jsonl(records, out_path):
    with io.open(out_path, "w", encoding="utf-8") as w:
        for rec in records:
            w.write(json.dumps(rec, ensure_ascii=False) + "\n")

def summarize_stats(clean_dir, scaled_dir):
    stats = {
        "languages": {},
        "total_clean_files": 0,
        "total_records": 0,
        "total_words": 0,
        "splits": {},
    }
    # Count cleaned jsonl
    for lang in ["amharic", "oromo"]:
        lang_dir = os.path.join(clean_dir, lang)
        word_count = 0
        file_count = 0
        rec_count = 0
        for root, _, files in os.walk(lang_dir):
            for fn in files:
                if fn.endswith(".jsonl"):
                    file_count += 1
                    path = os.path.join(root, fn)
                    with io.open(path, "r", encoding="utf-8") as r:
                        for line in r:
                            try:
                                rec = json.loads(line)
                            except Exception:
                                continue
                            rec_count += 1
                            word_count += len(rec.get("text", "").split())
        stats["languages"][lang] = {"files": file_count, "records": rec_count, "words": word_count}
        stats["total_clean_files"] += file_count
        stats["total_records"] += rec_count
        stats["total_words"] += word_count

    # Check scaled splits
    for lang in ["amharic", "oromo"]:
        splits = {}
        for split in ["train", "dev", "test"]:
            split_counts = {}
            for fmt in ["csv", "jsonl"]:
                path = os.path.join(scaled_dir, lang, f"{lang}_{split}.{fmt}")
                split_counts[fmt] = os.path.exists(path)
            splits[split] = split_counts
        stats["splits"][lang] = splits

    return stats

# Heuristic language label (not detection) to be used defensively
def detect_language_label(path_hint):
    if "amharic" in path_hint.lower():
        return "amharic"
    if "oromo" in path_hint.lower() or "afaan" in path_hint.lower():
        return "oromo"
    return "unknown"