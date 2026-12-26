# Split the epub2txt output into 174 chapters, 7 word-balanced chunks with "=== CHAPTER N: Title ===" markers,
# and write chtitles.json. Usage: python3 -I split.py lyra.txt OUTDIR
import re, json, sys
src, out = sys.argv[1], sys.argv[2]
t = open(src).read()
parts = re.split(r'^#### (.*)$', t, flags=re.M)[1:]
ch = [(parts[i], parts[i + 1]) for i in range(0, len(parts), 2) if parts[i] not in ('title-page.xhtml', 'contents.xhtml')]
w = [len(c[1].split()) for c in ch]
tot = sum(w); n = 7; tgt = tot / n; chunks = [[]]; acc = 0
for i, c in enumerate(ch):
    if acc > tgt * len(chunks) and len(chunks) < n: chunks.append([])
    chunks[-1].append(i); acc += w[i]
for k, idx in enumerate(chunks):
    with open(f"{out}/chunk{k+1}.txt", "w") as f:
        for i in idx:
            title = ch[i][1].strip().split('\n')[0].strip()
            f.write(f"\n=== CHAPTER {i+1}: {title} ===\n{ch[i][1]}")
    print(k + 1, idx[0] + 1, idx[-1] + 1, sum(w[i] for i in idx))
json.dump([c[1].strip().split('\n')[0].strip() for c in ch], open(f"{out}/chtitles.json", "w"))
