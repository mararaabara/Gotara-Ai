# scripts/clean_oromo.py
import os
import io
import json
from datetime import datetime
from multiprocessing import Pool, cpu_count
from tqdm import tqdm

from .utils import normalize_unicode, strip_emojis, strip_punct, tokenize_lower, remove_duplicates_and_empty, write_jsonl

# Afaan Oromo language-specific cleaning:
# - Primary script is Latin with specific diacritics (e.g., 'dh', 'kh' digraphs, but treat as plain text tokens)
# - Preserve Latin letters and basic Oromo orthography; remove Ethiopic block if present in Oromo sources
import re
REMOVE_ETHIOPIC = re.compile(r"[\u1200-\u137F]")  # strip Ethiopic from Oromo sources
LATIN_LETTERS = re.compile(r"[^a-zA-Z0-9\s’']")   # keep Latin, digits, spaces, apostrophes

def clean_line_oromo(line):
    line = normalize_unicode(line)
    line = strip_emojis(line)
    # Remove Ethiopic block characters to reduce cross-language contamination
    line = REMOVE_ETHIOPIC.sub(" ", line)
    # Retain Latin letters, digits, whitespace, and apostrophes
    line = LATIN_LETTERS.sub(" ", line)
    # Remove general punctuation
    line = strip_punct(line)
    line = tokenize_lower(line)
    return line

def process_file(args):
    in_path, out_dir, meta = args
    fname = os.path.basename(in_path)
    out_jsonl = os.path.join(out_dir, f"{os.path.splitext(fname)[0]}_clean.jsonl")

    with io.open(in_path, "r", encoding="utf-8", errors="ignore") as r:
        lines = [l.strip() for l in r if l.strip()]

    cleaned = []
    batch_size = 5000
    for i in range(0, len(lines), batch_size):
        batch = lines[i : i + batch_size]
        batch_clean = [clean_line_oromo(b) for b in batch]
        batch_clean = remove_duplicates_and_empty(batch_clean)
        for b in batch_clean:
            cleaned.append({
                "text": b,
                "language": "oromo",
                "source_name": meta["source_name"],
                "timestamp": meta["timestamp"],
                "cleaning_status": "cleaned",
                "origin_file": fname
            })

    write_jsonl(cleaned, out_jsonl)
    return out_jsonl

def clean_oromo_corpus(input_paths, out_dir, source_name, timestamp, batch_id):
    os.makedirs(out_dir, exist_ok=True)
    meta = {"source_name": source_name, "timestamp": timestamp, "batch_id": batch_id}

    tasks = [(p, out_dir, meta) for p in input_paths]
    workers = max(1, cpu_count() - 1)
    outputs = []
    with Pool(processes=workers) as pool:
        for res in tqdm(pool.imap_unordered(process_file, tasks), total=len(tasks), desc="Cleaning Oromo"):
            outputs.append(res)
    return outputs