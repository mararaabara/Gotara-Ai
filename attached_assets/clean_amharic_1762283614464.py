# scripts/clean_amharic.py
import os
import io
import json
from datetime import datetime
from multiprocessing import Pool, cpu_count
from tqdm import tqdm

from .utils import normalize_unicode, strip_emojis, strip_punct, tokenize_lower, remove_duplicates_and_empty, write_jsonl

# Amharic (አማርኛ) language-specific cleaning:
# - Preserve Ethiopic block characters \u1200-\u137F
# - Remove Latin-only noise within Amharic sources
# - Optional normalization of Ethiopic punctuation (፣ ።) to space
AMHARIC_KEEP_PATTERN = r"[^\u1200-\u137F\s፣።]"
import re
REMOVE_NON_AMHARIC = re.compile(AMHARIC_KEEP_PATTERN)
ETHIOPIC_PUNCT = re.compile(r"[፣።፤፥፦]")

def clean_line_amharic(line):
    line = normalize_unicode(line)
    line = strip_emojis(line)
    # Normalize Ethiopic punctuation to space
    line = ETHIOPIC_PUNCT.sub(" ", line)
    # Remove non-Amharic chars but allow whitespace
    line = REMOVE_NON_AMHARIC.sub(" ", line)
    # Remove general punctuation outside letters/digits
    line = strip_punct(line)
    line = tokenize_lower(line)
    return line

def process_file(args):
    in_path, out_dir, meta = args
    fname = os.path.basename(in_path)
    out_jsonl = os.path.join(out_dir, f"{os.path.splitext(fname)[0]}_clean.jsonl")

    with io.open(in_path, "r", encoding="utf-8", errors="ignore") as r:
        lines = [l.strip() for l in r if l.strip()]

    # Batch processing to reduce memory spikes
    cleaned = []
    batch_size = 5000
    for i in range(0, len(lines), batch_size):
        batch = lines[i : i + batch_size]
        batch_clean = [clean_line_amharic(b) for b in batch]
        batch_clean = remove_duplicates_and_empty(batch_clean)
        for b in batch_clean:
            cleaned.append({
                "text": b,
                "language": "amharic",
                "source_name": meta["source_name"],
                "timestamp": meta["timestamp"],
                "cleaning_status": "cleaned",
                "origin_file": fname
            })

    # Cache: write cleaned per file
    write_jsonl(cleaned, out_jsonl)
    return out_jsonl

def clean_amharic_corpus(input_paths, out_dir, source_name, timestamp, batch_id):
    os.makedirs(out_dir, exist_ok=True)
    meta = {"source_name": source_name, "timestamp": timestamp, "batch_id": batch_id}

    tasks = [(p, out_dir, meta) for p in input_paths]
    workers = max(1, cpu_count() - 1)
    outputs = []
    with Pool(processes=workers) as pool:
        for res in tqdm(pool.imap_unordered(process_file, tasks), total=len(tasks), desc="Cleaning Amharic"):
            outputs.append(res)
    return outputs