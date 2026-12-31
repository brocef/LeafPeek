"""Which runs of the book of the Market Analyzer differ between two commits by more than the two new fields of the dragged item. It only reads."""

import gzip
import json
import subprocess
import sys


def runs(commit):
    packed = subprocess.run(["git", "show", f"{commit}:rust/books/market-played.jsonl.gz"], capture_output=True, check=True).stdout
    found = {}
    for line in gzip.decompress(packed).decode().split("\n")[1:-1]:
        message = json.loads(line)
        found.setdefault(message["run"], []).append(message)
    return found


def without(value):
    if isinstance(value, dict):
        return {name: without(one) for name, one in value.items() if name not in ("near", "at_description")}
    return [without(one) for one in value] if isinstance(value, list) else value


before, after = map(runs, sys.argv[1:])
print("runs before:", len(before), "| gone:", [run for run in before if run not in after])
print("exactly the same:", sum(messages == after.get(run) for run, messages in before.items()))
print("different by more than the two fields:", [run for run, messages in before.items() if messages != without(after.get(run))])
print("new:", [(run, len(messages)) for run, messages in after.items() if run not in before])
