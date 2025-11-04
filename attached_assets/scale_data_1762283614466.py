# scripts/scale_data.py
import os
import io
import json
import math
import random
from datetime import datetime
import pandas as pd

def read_jsonl(path):
    with io.open(path, "r", encoding="utf-8") as r:
        for line in r:
            try:
                yield json.loads(line)
            except Exception:
                continue

def split_and_save(cleaned_jsonl_paths, out_dir, language):
    os.makedirs(out_dir, exist_ok=True)

    # Aggregate records
    records = []
    for p in cleaned_jsonl_paths:
        records.extend(list(read_jsonl(p)))

    if not records:
        return

    # Shuffle for random split
    random.seed(42)
    random.shuffle(records)

    n = len(records)
    n_train = math.floor(0.8 * n)
    n_dev = math.floor(0.1 * n)
    n_test = n - n_train - n_dev

    train = records[:n_train]
    dev = records[n_train : n_train + n_dev]
    test = records[n_train + n_dev :]

    # Convert to DataFrame for CSV
    def to_df(recs):
        return pd.DataFrame(recs, columns=["text", "language", "source_name", "timestamp", "cleaning_status", "origin_file"])

    # Write CSV
    to_df(train).to_csv(os.path.join(out_dir, f"{language}_train.csv"), index=False, encoding="utf-8")
    to_df(dev).to_csv(os.path.join(out_dir, f"{language}_dev.csv"), index=False, encoding="utf-8")
    to_df(test).to_csv(os.path.join(out_dir, f"{language}_test.csv"), index=False, encoding="utf-8")

    # Write JSONL
    def write_jsonl(recs, name):
        path = os.path.join(out_dir, f"{language}_{name}.jsonl")
        with io.open(path, "w", encoding="utf-8") as w:
            for rec in recs:
                w.write(json.dumps(rec, ensure_ascii=False) + "\n")

    write_jsonl(train, "train")
    write_jsonl(dev, "dev")
    write_jsonl(test, "test")