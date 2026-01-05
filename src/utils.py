import json
import os
import hashlib
from datetime import datetime

# Simple file reading wrapper
def read_text(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()

def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)

def load_jsonl(filepath):
    data = []
    with open(filepath, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            try:
                data.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"Skipping bad line {i+1} in {filepath}: {e}")
                continue
    return data

def write_jsonl(filepath, data):
    with open(filepath, "w", encoding="utf-8") as f:
        for item in data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

def append_jsonl(filepath, item):
    with open(filepath, "a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")

# Need this to track if datasets change between runs
def get_file_hash(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        # Reading in chunks 
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()

def get_timestamp():
    # Returns format: 20250103_143000
    return datetime.now().strftime("%Y%m%d_%H%M%S")

def clean_filename(text):
    # keeping  alphanumeric and underscores
    return "".join([c if c.isalnum() else "_" for c in text]).strip("_")