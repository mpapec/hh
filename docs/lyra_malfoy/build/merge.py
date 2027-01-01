import json, glob, re, sys, collections
S = __import__('os').path.dirname(__import__('os').path.abspath(__file__)) + '/'
OUT = sys.argv[1]
titles = json.load(open(S + "chtitles.json"))
NCH = len(titles)

# chapter texts in spine order
t = open(S + "lyra.txt").read()
parts = re.split(r'^#### (.*)$', t, flags=re.M)[1:]
chtext = [parts[i + 1] for i in range(0, len(parts), 2) if parts[i] not in ('title-page.xhtml', 'contents.xhtml')]
assert len(chtext) == NCH

# id fixes: (chunk, old) -> new ; global aliases
GLOBAL = {"james-mp": "jamesmp", "jamesjr": "jamesmp", "james-child": "jamesmp",
          "lily-krum": "lilyk", "lilykrum": "lilyk", "lily-child": "lilyk", "lilyjr": "lilyk",
          "shacklebolt": "kingsley", "albus-krum": "albus"}
PER = {("5", "james"): "jamesmp"}
DROP = {"sariputra", "buddha", "christ", "joseph", "magdalene", "maryam", "yosef", "sextus", "pigwidgeon", "crookshanks"}  # religious/real figures & pets: keep out
def fix(ch, i):
    return PER.get((ch, i), GLOBAL.get(i, i))

NAMEFIX = {"jamesmp": "James Malfoy-Potter", "lilyk": "Lily Krum", "lucia": "Lucia Malfoy-Potter", "mira": "Mira Malfoy-Potter", "draco": "Draco Malfoy-Potter", "igor": "Igor Krum", "albus": "Albus Krum", "irina": "Irina Krum", "shiva": "Lord Shiva", "parvati": "Lady Shakti"}
ROLEFIX = {"lilyk": "Hermione and Viktor's daughter, raised in the shared Malfoy-Potter household; James's constant playmate.",
           "jamesmp": "Lyra and Harry's son, raised in the shared household; Lily's constant playmate."}
LABEL = {"voldemort": "Voldemort", "myrtle": "Myrtle", "jamesmp": "James jr", "lilyk": "Lily jr", "mcgonagall": "McGonagall",
         "dumbledore": "Dumbledore", "kingsley": "Kingsley", "padmasambhava": "Padmasambhava", "shiva": "Lord Shiva", "parvati": "Lady Shakti"}

EXTRA_AKA = {"lyra": ["the scary girl"]}
GROUPS = {"malfoy": {"label": "Malfoy & Black families", "slot": 1},
          "potter": {"label": "Potters & the Malfoy-Potter household", "slot": 2},
          "weasley": {"label": "Weasley family", "slot": 3},
          "hogwarts": {"label": "Hogwarts", "slot": 4},
          "eater": {"label": "Voldemort & Death Eaters", "slot": 5},
          "ministry": {"label": "Order, Ministry & Aurors", "slot": 6},
          "divine": {"label": "Gods, angels & immortals", "slot": 7},
          "other": {"label": "Others", "slot": 8}}
GOVR = {"lyra": "malfoy", "lucius": "malfoy", "narcissa": "malfoy", "andromeda": "malfoy", "sirius": "malfoy", "regulus": "malfoy",
        "bellatrix": "eater", "harry": "potter", "james": "potter", "lily": "potter", "viktor": "potter", "hermione": "hogwarts",
        "ron": "weasley", "ginny": "weasley", "kreacher": "other", "winky": "other", "dobby": "other", "teddy": "other",
        "calypso": "divine", "hecate": "divine", "colette": "other", "sasha": "other", "galina": "other", "jamesmp": "potter", "lucia": "potter", "mira": "potter", "lilyk": "potter", "igor": "potter", "albus": "potter", "irina": "potter", "kingsley": "ministry", "draco": "potter", "dudley": "other",
        "cedric": "hogwarts", "lorena": "hogwarts", "vasili": "hogwarts", "joan": "other", "alice": "hogwarts", "amy": "hogwarts", "luna": "hogwarts", "kate": "hogwarts", "slughorn": "hogwarts", "barney": "hogwarts", "charles": "hogwarts",
        "louis": "weasley", "michael": "weasley", "victoire": "weasley", "theodore": "other", "daphne": "other",
        "satan": "divine", "jewel": "divine", "shiva": "divine", "parvati": "divine", "peter": "eater", "snape": "hogwarts", "dumbledore": "hogwarts", "mcgonagall": "hogwarts"}
def bucket(pid, g, species):
    if pid in GOVR: return GOVR[pid]
    g = (g or "").lower(); sp = (species or "").lower()
    if any(k in sp for k in ("god", "angel", "immortal", "deity", "titan", "nymph")) or any(k in g for k in ("heaven", "holy", "god")): return "divine"
    if "malfoy-potter" in g or "household" in g: return "potter"
    if "death eater" in g or "voldemort" in g: return "eater"
    if "malfoy" in g or "black" in g: return "malfoy"
    if "weasley" in g: return "weasley"
    if "hogwarts" in g: return "hogwarts"
    if any(k in g for k in ("ministry", "auror", "order")): return "ministry"
    return "other"

people = {}; edges = {}; family = {}; present = collections.defaultdict(set)
files = sorted(glob.glob(S + "chunk*.json"), key=lambda f: int(re.search(r"chunk(\d+)", f).group(1)))
for f in files:
    ck = re.search(r"chunk(\d+)", f).group(1)
    d = json.load(open(f))
    for c in d["characters"]:
        pid = fix(ck, c["id"])
        if pid in DROP: continue
        p = people.setdefault(pid, {"id": pid, "names": [], "aliases": set(), "sex": [], "species": [], "group": [], "house": [], "ages": [], "fate": [], "role": [], "quotes": [], "first": 999, "imp": []})
        p["names"].append(c.get("name") or pid); p["aliases"].update(c.get("aliases") or [])
        for k in ("sex", "species", "group", "house"):
            if c.get(k): p[k].append(c[k])
        for a in c.get("age_statements") or []:
            if a and a.get("ch"): p["ages"].append([a["ch"], a.get("age", ""), a.get("text", "")])
        if c.get("fate"): p["fate"].append((int(ck), c["fate"]))
        if c.get("role"): p["role"].append((int(ck), c["role"]))
        q = c.get("quote")
        if isinstance(q, dict) and q.get("text"): p["quotes"].append((q.get("ch", 0), q["text"]))
        if c.get("first_ch"): p["first"] = min(p["first"], int(c["first_ch"]))
        p["imp"].append(c.get("mentions_note", ""))
    for r in d["relationships"]:
        a, b = fix(ck, r["a"]), fix(ck, r["b"])
        if a in DROP or b in DROP or a == b: continue
        k = tuple(sorted((a, b)))
        for s in r["stages"]:
            if s.get("type") in ("love", "dated", "family", "friend", "mentor", "hostile") and s.get("ch"):
                edges.setdefault(k, []).append([int(s["ch"]), s["type"], s.get("note", "")])
                present[int(s["ch"])].update(k)
    for x in d.get("family") or []:
        a, b = fix(ck, x["a"]), fix(ck, x["b"])
        if a in DROP or b in DROP or a == b: continue
        kind = x["kind"]
        if kind == "godparent": continue
        k = (kind, a, b) if kind in ("parent", "ancestor") else (kind,) + tuple(sorted((a, b)))
        family[k] = min(family.get(k, 999), int(x.get("ch") or 999))

# children's parents, checked against the text (ch49, 55, 81, 86, 99, 111, 160)
KIDS = {"jamesmp": ("lyra", "harry"), "lucia": ("lyra", "harry"), "mira": ("lyra", "harry"), "draco": ("lyra", "harry"),
        "lilyk": ("hermione", "viktor"), "igor": ("hermione", "viktor"), "albus": ("hermione", "viktor"), "irina": ("hermione", "viktor")}
KIDFIRST = {}
for k in list(family):
    if k[0] == "parent" and k[2] in KIDS:
        KIDFIRST[k[2]] = min(KIDFIRST.get(k[2], 999), family[k]); del family[k]
for kid, pars in KIDS.items():
    if kid not in people: continue
    c = min(KIDFIRST.get(kid, 999), people[kid]["first"])
    for par in pars: family[("parent", par, kid)] = c
    people[kid]["role"] = [(9, f"{people[pars[0]]['names'][0].split()[0]} and {people[pars[1]]['names'][0].split()[0]}'s child, raised in the shared Malfoy-Potter household." )] + [r for r in people[kid]["role"] if "household" not in r[1].lower() or "child" in r[1].lower()][:0]
for k in list(edges):
    kid = next((x for x in k if x in KIDS), None)
    if kid:
        other = k[0] if k[1] == kid else k[1]
        if other in ("lyra", "harry", "hermione", "viktor"):
            real = other in KIDS[kid]
            edges[k] = [[s[0], "family" if real else "mentor", ("Their child" if real else "Co-parent in the shared household")] for s in edges[k][:1]]
for k in list(edges):
    if "lilyk" in k and ("lyra" in k or "harry" in k):
        edges[k] = [s for s in edges[k] if not (s[1] == "family" and "daughter" in s[2].lower())] or edges[k]

# mentions per chapter
STOP = {"Malfoy", "Potter", "Weasley", "Krum", "Black", "Mr", "Mrs", "Miss", "Lord", "Lady", "The", "Professor", "Mom", "Mommy", "Dad", "Daddy", "Mother", "Father", "Granny", "Grandma", "Grandpa", "Sir", "Madam"}
AMBIG = {"James": ("james", "jamesmp"), "Lily": ("lily", "lilyk"), "Albus": ("dumbledore", "albus"), "Draco": (None, "draco")}
pats = {}
for pid, p in people.items():
    forms = set()
    for n in p["names"] + list(p["aliases"]):
        n = re.sub(r'\(.*?\)', '', n).strip()
        if not n or not n[0].isupper(): continue
        forms.add(n)
        first = n.split()[0]
        if first not in STOP and len(first) > 2: forms.add(first)
    forms = {f for f in forms if f not in STOP and f not in AMBIG}
    if pid == "harry": forms.add("Potter")
    if pid == "voldemort": forms |= {"Dark Lord", "Voldemort"}
    if pid == "dumbledore": forms |= {"Dumbledore", "Headmaster"}
    pats[pid] = re.compile(r'\b(?:' + "|".join(sorted(map(re.escape, forms), key=len, reverse=True)) + r')\b') if forms else None
men = {pid: [0] * NCH for pid in people}
for i, txt in enumerate(chtext):
    ch = i + 1
    for pid, pat in pats.items():
        if pat: men[pid][i] += len(pat.findall(txt))
    for tok, (old, new) in AMBIG.items():
        n = len(re.findall(r'\b' + tok + r'\b(?! Potter| Dumbledore)', txt))
        if not n: continue
        newp = new in people and people[new]["first"] <= ch
        who = new if newp and (old is None or old not in present[ch]) and (old is None or ch >= people[new]["first"]) else old
        if tok == "Draco" and not newp: who = None
        if who in men: men[who][i] += n
    # full names that the ambiguous tokens skip
    men["james"][i] += len(re.findall(r'\bJames Potter\b', txt)) if "james" in men else 0
    men["lily"][i] += len(re.findall(r'\bLily (?:Potter|Evans)\b', txt)) if "lily" in men else 0
    if "dumbledore" in men: pass
# someone with a relationship event in a chapter is in it, even if the text only says "she" there
for ch, ids in present.items():
    for pid in ids:
        if pid in men and 1 <= ch <= NCH and men[pid][ch - 1] == 0: men[pid][ch - 1] = 1

def pick(lst):
    return collections.Counter(lst).most_common(1)[0][0] if lst else ""
def best_age(p):
    nums = sorted({int(n) for a in p["ages"] for n in re.findall(r'\d+', str(a[1])) if 0 < int(n) < 10000})
    if nums: return str(nums[0]) if len(nums) == 1 else f"{nums[0]}–{nums[-1]}"
    if any("adult" in str(a[1]).lower() or "20s" in str(a[1]) for a in p["ages"]): return "adult"
    return ""

out_people = []
for pid, p in people.items():
    total = sum(men[pid])
    first = min(p["first"], next((i + 1 for i, v in enumerate(men[pid]) if v), 999))
    if first > NCH: continue
    edge_n = sum(1 for k in edges if pid in k)
    if total < 2 and edge_n == 0 and pid not in ("lyra", "harry"): continue
    name = NAMEFIX.get(pid) or max(p["names"], key=lambda n: (len(n.split()) <= 3, len(n)))
    name = re.sub(r'\s*\(.*?\)', '', name)
    label = LABEL.get(pid) or (name.split()[0] if name.split()[0] not in ("Lord", "Lady", "Mr.", "Mrs.", "Madam", "Professor", "Saint", "St.") else name)
    roles = sorted(p["role"]); role = ROLEFIX.get(pid) or max(roles, key=lambda r: len(r[1]))[1]
    fate = sorted(p["fate"])[-1][1] if p["fate"] else ""
    q = sorted(p["quotes"], key=lambda q: -len(q[1]))
    q = next((x for x in q if len(x[1].split()) <= 30), q[-1] if q else None)
    sex = pick([s for s in p["sex"] if s in ("F", "M")]) or "?"
    ages = sorted({(a[0], f'{a[1]} ("{a[2][:80]}")' if a[2] else str(a[1])) for a in p["ages"]})
    base = {w.lower() for w in re.findall(r"[\w'-]+", name)}
    aka, seenl = [], set()
    for a in sorted(p["aliases"] | set(p["names"]), key=lambda a: (len(a), a)):
        a = re.sub(r'\s*\(.*?\)', '', a).strip(" '\"")
        al = re.sub(r'^the ', '', a.lower())
        if not a or al in seenl or al == name.lower(): continue
        if not (re.search(r'[A-Z]', a) or al.startswith("the ")) : continue
        if al in base or al in ("mom", "mommy", "dad", "daddy", "mother", "father", "sister", "brother", "grandma", "grandpa"): continue
        if len(a) > 40: continue
        seenl.add(al); aka.append(a)
    aka = EXTRA_AKA.get(pid, []) + aka
    out_people.append({"id": pid, "name": name, "label": label, "sex": sex, "aka": aka[:12],
                       "species": pick(p["species"]), "group": bucket(pid, pick(p["group"]), pick(p["species"])),
                       "house": pick([h for h in p["house"] if h not in ("unknown",)]) or "—",
                       "age": best_age(p), "ages": [list(a) for a in ages][:6], "fate": fate, "role": role,
                       "quote": q[1] if q else "", "qch": q[0] if q else 0, "first": first, "men": men[pid]})
keep = {p["id"] for p in out_people}
out_edges = []
for (a, b), st in edges.items():
    if a not in keep or b not in keep: continue
    st = sorted(st, key=lambda s: s[0]); ded = []
    PAST = re.compile(r'^\s*(recall|recalled|recalls|past|remembered|memory|flashback|formerly|in the past|years ago)\b|\b(old|former) crush\b', re.I)
    for s in st:
        past = bool(PAST.match(s[2]) or re.search(r'\b(old|former) crush\b', s[2], re.I))
        if ded and ded[-1][1] == s[1] and not past: continue
        ded.append(s + [1] if past else s)
    # keep every status change (no cap), so the line always shows the latest one
    out_edges.append([a, b, ded])
SIB = {("bellatrix", "narcissa"), ("andromeda", "narcissa"), ("andromeda", "bellatrix"), ("regulus", "sirius"), ("ginny", "ron"), ("george", "ron"), ("aberforth", "dumbledore"), ("bill", "ron"), ("charlie", "ron"),
       ("alice", "lorena"), ("louis", "victoire"), ("antonin", "mikhail")}
family[("sibling", "andromeda", "bellatrix")] = min(family.get(("sibling", "andromeda", "bellatrix"), 999), family.get(("sibling", "andromeda", "narcissa"), 999))
for k in list(family):
    if k[0] == "sibling" and (k[1], k[2]) not in SIB and (k[2], k[1]) not in SIB: del family[k]
# Weasley children: the extraction gave some only Arthur as parent; Molly is their mother too (as in the original series)
for k in list(family):
    if k[0] == "parent" and k[1] == "arthur" and ("parent", "molly", k[2]) not in family:
        family[("parent", "molly", k[2])] = family[k]
pk = collections.defaultdict(set)
for k in family:
    if k[0] == "parent": pk[k[1]].add(k[2])
def desc(a, b, seen=()):
    return any(c == b or (c not in seen and desc(c, b, seen + (c,))) for c in pk[a])
for k in list(family):
    if k[0] == "ancestor" and desc(k[1], k[2]): del family[k]
out_family = [[k[0], k[1], k[2], c] for k, c in family.items() if k[1] in keep and k[2] in keep and c <= NCH]
# every family tie also gets a network line
_have = {frozenset(e[:2]) for e in out_edges}
_nm = {p["id"]: p["label"] for p in out_people}
for k, a2, b2, c in out_family:
    if k == "ancestor" or frozenset((a2, b2)) in _have: continue
    note = {"spouse": f"{_nm[a2]} and {_nm[b2]} are married", "parent": f"{_nm[a2]} is {_nm[b2]}'s parent", "sibling": f"{_nm[a2]} and {_nm[b2]} are siblings"}[k]
    out_edges.append([a2, b2, [[c, "love" if k == "spouse" else "family", note]]]); _have.add(frozenset((a2, b2)))
ERAS = ["Author's essays", "Ancient past", "School years", "The war (6th–7th year)", "Just after the war", "Years later"]
def era(w):
    w0 = re.split(r';| with |, with', w.lower())[0]
    if "essay" in w0: return 0
    if "ancient" in w0: return 1
    if re.search(r'\b(6th|7th)\b', w0): return 3
    if re.search(r'\b(1st|2nd|3rd|4th|5th)\b|early years|age ~1', w0): return 2
    if "years later" in w0 or "heaven" in w0: return 5
    if "after the war" in w0: return 4
    return 5
when = {}
for f in files:
    for x in json.load(open(f)).get("story_time") or []: when[int(x["ch"])] = x["when"]
chera = [era(when.get(i + 1, "years later")) for i in range(NCH)]
lh = json.load(open(S + "lyraharry.json")) if __import__("os").path.exists(S + "lyraharry.json") else []
# a married couple's line ends as marriage (love), whatever earlier stages said
for e in out_edges:
    k = ("spouse",) + tuple(sorted(e[:2]))
    if k in family and family[k] <= NCH:
        cur = [x for x in e[2] if len(x) < 4]
        last = max(cur, key=lambda x: x[0]) if cur else None
        if last and last[1] != "love": last[1] = "love"
summ = [""] * NCH
for f in sorted(glob.glob(S + "summ*.json")):
    for x in json.load(open(f)): summ[int(x["ch"]) - 1] = x["summary"].strip()
json.dump({"chapters": titles, "summ": summ, "eras": ERAS, "chera": chera, "when": [when.get(i + 1, "") for i in range(NCH)], "lyraharry": lh, "groups": GROUPS, "people": sorted(out_people, key=lambda p: -sum(p["men"])),
           "edges": out_edges, "family": out_family}, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print(len(files), "chunks;", len(out_people), "people;", len(out_edges), "edges;", len(out_family), "family")
print(" ".join(f'{p["id"]}:{sum(p["men"])}' for p in sorted(out_people, key=lambda p: -sum(p["men"]))[:40]))
