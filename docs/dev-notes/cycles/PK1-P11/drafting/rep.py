"""Apply exact, unique replacements to a file: rep.py FILE PAIRS.py"""
import sys, runpy
path, pairs_file = sys.argv[1], sys.argv[2]
pairs = runpy.run_path(pairs_file)["PAIRS"]
text = open(path, encoding="utf-8").read()
for old, new in pairs:
    n = text.count(old)
    if n != 1:
        sys.exit(f"{path}: {n} matches for: {old[:80]!r}")
    text = text.replace(old, new)
open(path, "w", encoding="utf-8").write(text)
print(f"{path}: {len(pairs)} replacements")
