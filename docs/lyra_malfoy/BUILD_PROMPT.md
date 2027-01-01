# Build prompt: Lyra Malfoy character map

Give this whole file to a coding agent such as Claude Code, with shell and file tools, as its task. It describes how to rebuild https://mpapec.github.io/hh/lyra_malfoy/ from the book, step by step. It also covers every design and behaviour decision made while the page was built (see `chat.md` for the conversation itself).

Files in this folder that the prompt refers to:

| File | What it is |
|---|---|
| `index.html` | the finished page (reference implementation) |
| `data.json` | the finished data the page loads |
| `build/epub2txt.py` | epub to plain text |
| `build/split.py` | plain text to chapters, 7 chunks, `chtitles.json` |
| `build/summ1.json` … `summ12.json` | chapter summaries (step 3b), `[{ch, summary}]` |
| `build/chunk1.json` … `chunk13.json` | what the extraction agents produced (step 3): chunk1–7 = chapters 1–174 of the first edition, chunk8 = 174–189, chunk9 = 190–205, chunk10 = 206–215, chunk11 = 216–220, chunk12 = 221–225, chunk13 = 226–229 |
| `build/merge.py` | chunk JSON + book text to `data.json` (step 4) |
| `build/chtitles.json` | chapter titles |
| `build/lyraharry.json` | 14 verified Lyra–Harry quotes; merge.py copies them into data.json, but the page no longer shows them |

The book text itself (`lyra.txt`, `chunk*.txt`) is **not** published; you need your own copy of the epub.

**Exact copy or fresh rebuild.** LLM extraction is not deterministic.
- **Same data, same page:** use the published `build/chunk*.json` in step 3 instead of running the agents. Then steps 4–7 give the same `data.json` and page.
- **From scratch:** run step 3. The result has the same structure and features, but character details will differ slightly.

---

## The prompt

You are building a single-page, interactive character map for the novel **"Lyra Malfoy" by Danijel Turina**. It's a Harry Potter fan fiction in which Draco Malfoy is replaced by a girl, Lyra Malfoy, who grows from Harry's school rival into his wife. Publish it on GitHub Pages at `docs/lyra_malfoy/` in the repository `mpapec/hh` (branch `master`, Pages serves `docs/`).

### 0. Inputs and environment

- The book: `lm_1_20261231_1.epub` (in `LyraMalfoy.zip`, Dropbox link from the user; a PDF of the same book is in the zip too, use the epub). It has 229 chapters plus a title page and contents page. The chapters are dated blog-style entries: early ones are the author's essays about the idea, and later ones are scenes from different times, **not in story order**.
- Python 3 with no extra packages is enough for the data pipeline. The page uses d3 v7.8.5 from cdnjs and Google Fonts; there is no build step.
- Use a scratch folder for the book text and never commit it.

### 1. Epub to text

Run `python3 -I build/epub2txt.py book.epub lyra.txt`. It walks the OPF spine in order, strips tags, and writes each spine file as `#### <file name>` followed by its text, with no blank lines.

### 2. Split into chapters and chunks

Run `python3 -I build/split.py lyra.txt BUILD`. It does three things:
- Drops `title-page.xhtml` and `contents.xhtml`. That leaves 229 chapters, and the first line of each is its title.
- Writes `chtitles.json`, a list of the 229 titles.
- Writes 7 word-balanced files `chunk1.txt` … `chunk7.txt`, where each chapter starts with `=== CHAPTER N: Title ===` and N is the global number.

**How the published data was made:** the book grew. The first edition (`lm_1_20261219_2.epub`, 174 chapters) was split into 7 chunks: 1–21, 22–52, 53–81, 82–109, 110–126, 127–149 and 150–174. When the 205-chapter edition arrived, chapters 1–173 were unchanged, so only chapters 174–205 were extracted again, as `chunk8` (174–189) and `chunk9` (190–205), with the same agent prompt plus the list of ids already in use (see step 3). To reproduce exactly, use the published `chunk1–9.json`. From scratch, run `split.py` on the new text and extract its 7 chunks; the results will differ slightly. The 2026-12-28 edition (`lm_1_20261228_1.epub`, 215 chapters, 1–205 unchanged) added `chunk10` (206–215) and `summ9`; `merge.py` reads chunk numbers with `chunk(\d+)` (a single-digit pattern would read chunk10 as chunk1). In chunk10 "the Lord"/"the Presence" is **Lord Vishnu** (confirmed by the user), so his ties to Igor and Calypso in ch 210 stay. The 2026-12-29 edition (`lm_1_20261229_1.epub`, 220 chapters, 1–215 unchanged) added `chunk11` (216–220) and `summ10`; the agent was told that "the Lord" is `vishnu` and to record people who are present but only called "she/he". The 2026-12-30 edition (`lm_1_20261230_1.epub`, 225 chapters, 1–220 unchanged apart from a blank line) added `chunk12` (221–225, extracted by reading the five chapters directly with the same brief; new character Theodore Nott, Amy's father; Daphne gets the alias "Daphne Nott") and `summ11`. Hostile ties checked against the text (2026-12-31) and corrected in the chunk files: the ch 82 Lyra–Dumbledore stage ("disarmed him under Voldemort's orders", hostile) was removed, since she was forced and begged him for help; Molly–Fleur ch 32 is `family` ("Molly admits offending her daughter-in-law"); Evelyn–Lyra ch 103 is `friend` (a diplomatic protest that ends in agreement); chunk12 adds Daphne–Lyra ch 222 `friend`. Kept as hostile on purpose: Lyra–Dudley (ch 21 payback) and Dobby–Lucius (only Lucius's later regret). Result: 31 ties end hostile. The 2026-12-31 edition (`lm_1_20261231_1.epub`, 229 chapters, 1–225 unchanged) added `chunk13` (226–229, read directly: the Dolohovs — Vasili's parents Andrei and Katya (Katarina, of Romanov descent), his sister Masha (`maria`), grandfather Mikhail and great-uncle Antonin; `merge.py`'s sibling list `SIB` gets (antonin, mikhail), since sibling links are only kept for listed pairs) and `summ12`. Ages "mid-thirties" are recorded as "~35" (the age parser reads the first number).

### 3. Extract characters with 7 parallel agents

Start one sub-agent per chunk, all at the same time, each with this prompt, replacing `K` and the paths:

> You are extracting structured character data from part of a novel for a character-network visualisation. Read the WHOLE file `BUILD/chunkK.txt` (use the Read tool; read it in parts with offset/limit if needed — do not skip any). It is part of "Lyra Malfoy" by Danijel Turina, a Harry Potter fan fiction where Draco Malfoy is replaced by a girl, Lyra Malfoy, who ends up as Harry's wife. Chapters are marked "=== CHAPTER N: Title ===" (N is the global chapter number; keep it). Some chapters are the author's essays about the concept; others are story scenes, not in time order.
>
> Write ONE JSON file: `BUILD/chunkK.json` with this shape:
> ```
> {
>  "characters": [ {"id": "lowercase-id", "name": "Full Name", "aliases": ["forms used in the text"], "sex": "F|M|?", "species": "human|house-elf|goblin|ghost|werewolf|god|other...", "group": "short affiliation e.g. Malfoy family / Weasley family / Hogwarts staff / Death Eaters / Order of the Phoenix / Ministry / Aurors / Durmstrang / other", "house": "Gryffindor|Slytherin|Ravenclaw|Hufflepuff|—|unknown", "age_statements": [{"ch": N, "text": "exact short quote stating or implying age", "age": "e.g. 13 / adult / ~17"}], "fate": "what happens to them in these chapters, short", "role": "1–2 sentences about who they are in THIS book", "quote": {"ch": N, "text": "one short characteristic quote, max 25 words, exact"}, "first_ch": N, "mentions_note": "rough importance: major/minor/cameo" } ],
>  "relationships": [ {"a": "id", "b": "id", "stages": [ {"ch": N, "type": "love|dated|family|friend|mentor|hostile", "note": "short, specific, max 12 words"} ] } ],
>  "family": [ {"kind": "parent|spouse|sibling|ancestor|godparent", "a": "id", "b": "id", "note": "a is parent of b, etc.", "ch": N} ],
>  "story_time": [ {"ch": N, "when": "e.g. essay / 1st year / 3rd year / 6th year / after the war / years later / unclear"} ]
> }
> ```
> Rules:
> - Use these ids when the character is one of them: lyra, harry, hermione, ron, ginny, cho, lucius, narcissa, bellatrix, voldemort, fenrir, alecto, dumbledore, snape, mcgonagall, lily, james, sirius, lupin, myrtle. For anyone else invent a simple lowercase id from the first name (e.g. "viktor", "kreacher", "calypso", "hecate", "molly", "arthur", "winky").
> - Include every named character who acts, speaks, or matters to the plot in these chapters, including children of Lyra and Harry, gods/deities, elves, etc. Skip mere passing name-drops with no role.
> - Do NOT include: characters from other works the author compares to (e.g. Salvos, Saffron, Matthew, Belzu from "Salvos universe"), real people (readers, the author, celebrities), or unnamed people.
> - Relationship types: love = romantic love/marriage/engagement; dated = brief or failed romance; family = blood or marriage kin; friend = friendship/alliance; mentor = teacher, protector, guardian, employer/servant loyalty; hostile = enemies, threats, killings, contempt. Add a new stage whenever the relationship changes type or a key event happens (max ~4 stages per pair). Every stage must be supported by the text of that chapter.
> - Ages: only record what the text states or clearly implies (e.g. "she was eleven", "fourteen-year-old", "after school"). Do not import ages from the original Harry Potter books.
> - story_time: one entry per chapter in your file.
> - Be faithful to the text; no guessing. Output must be valid JSON (check with: `python3 -I -c "import json;json.load(open('PATH'))"`).
>
> When done, reply with only: the file path, number of characters, number of relationships, and any notable characters that seem central in this part (one line).

The agents disagree on the children's ids and parents. Step 4 fixes that from facts checked in the text, so don't trust the agents there.

### 3b. Chapter summaries (8 parallel agents)

Split the chapters into 8 word-balanced parts (1–21, 22–52, 53–80, 81–109, 110–126, 127–149, 150–174, 175–205; then 206–215 as `summ9`, 216–220 as `summ10`, 221–225 as `summ11`, 226–229 as `summ12`), each chapter marked `=== CHAPTER N: Title ===`, and give each part to one agent with this brief: read the whole part; write `summN.json`, a list with one `{"ch": N, "summary": "..."}` per chapter in order; 1–2 plain sentences, 15–35 words, saying what happens and who is involved; essay chapters start with "Essay:"; use the map's names (Lyra, Harry, James jr, Lily jr, Lord Shiva, Lady Shakti, …); say when a flashback or later scene is set ("In their third year, …", "Years later, …"); faithful to the text, no spoilers from other chapters, no quote longer than 6 words. `merge.py` reads every `summ*.json` into `summ`.

### 4. Merge into data.json

Put `merge.py`, `chtitles.json`, `lyra.txt` and `chunk*.json` in one folder and run `python3 -I merge.py data.json`. Expected output: `13 chunks; 104 people; 282 edges; 78 family`. The script is the specification, but these are the rules it applies:

- **Ids:**
  - Merge duplicates:
    - `james-mp`, `jamesjr` and `james-child` become `jamesmp`
    - `lily-krum`, `lilykrum`, `lily-child` and `lilyjr` become `lilyk`
    - `shacklebolt` becomes `kingsley`
    - `albus-krum` becomes `albus`
  - In chunk 5, `james` means `jamesmp`.
- **Dropped:** religious and real figures, and pets (sariputra, buddha, christ, joseph, magdalene, maryam, yosef, sextus, pigwidgeon, crookshanks).
- **Children, checked in ch 49, 55, 81, 86, 99, 111 and 160:**
  - Lyra and Harry's children are `jamesmp` (James Malfoy-Potter), `lucia`, `mira` and `draco` (Draco Malfoy-Potter).
  - Hermione and Viktor's children are `lilyk` (Lily Krum), `igor`, `albus` (Albus Krum) and `irina`.
  - Parent ties are hard-coded to these pairs. A child's tie to the other couple becomes "mentor: co-parent in the shared household".
- **Groups:** there are 8 colour buckets, numbered by slot.
  - **The buckets:**
    1. Malfoy & Black families
    2. Potters & the Malfoy-Potter household
    3. Weasley family
    4. Hogwarts
    5. Voldemort & Death Eaters
    6. Order, Ministry & Aurors
    7. Gods, angels & immortals
    8. Others
  - **Hard overrides (the `GOVR` table):**
    - Bellatrix is in Death Eaters, and Hermione is in Hogwarts.
    - Viktor and all the children are in the Potters' household.
    - Kreacher, Winky, Dobby and Teddy are in Others.
    - From the new chapters: Lorena, Alice, Amy, Luna, Kate Brindlemore, Slughorn, Barney and Charles in Hogwarts; Louis, Michael and Victoire in Weasley; Theodore and Daphne in Others; Satan, the Jewel, Shiva and Parvati in Gods.
  - **Everyone else** is bucketed by keywords in their group and species.
- **Presence without a name:** after counting mentions, anyone with a relationship stage in a chapter gets at least 1 mention there (some chapters only say "she"; e.g. Lucia in ch 213), so the This chapter view shows them.
- **Edge stages (status over time):** sort each pair's stages by chapter and drop a stage only when it repeats the previous type; **keep all of them, no cap** (an earlier version cut at 6 and lost late changes such as Viktor and Hermione's marriage). A stage whose note starts with Recall/Recalled/Recalls/Past/Remembered/Memory/Flashback/Formerly/"In the past"/"Years ago", or mentions an "old/former crush", is a remembered past event: write it as `[ch, type, note, 1]`. A married couple's (family `spouse`) latest present-day stage is set to `love`.
- **Page, `stageAt(e, n)`:** the line's status at chapter n is the latest present-day stage reached (on a tie in one chapter, the later one wins); a remembered stage (4th element 1) is used only if the pair has no present-day stage yet.
- **Weasley parents:** the extraction gave Bill and George only Arthur as parent (the book never names their mother); add Molly as parent wherever Arthur is, as in the original series, so all four children hang from the couple. 
- **Siblings:** only this whitelist is kept: Bellatrix, Narcissa and Andromeda with one another; Regulus and Sirius; Ron with Ginny, George, Bill and Charlie; Aberforth and Dumbledore; Alice and Lorena Huxley; Louis and Victoire. (Shiva and Shakti are deliberately not tied to Vishnu or anyone else in the family tree; only their own marriage stays.) Figurative "siblings" (Hermione called Harry's sister, Lucia and Lily jr in the shared household) are dropped this way.
- **Ancestors:** an "ancestor" tie is dropped when a chain of parents already covers it.
- **Mentions per chapter:** regex over every name and alias, plus first names that aren't titles or surnames. Ambiguous tokens are resolved by chapter:
  - James: James Potter or the child James jr
  - Lily: Lily Potter or Lily jr
  - Albus: Dumbledore or Albus Krum
  - Draco: only the child Draco
  - "Potter" counts for Harry, "Dark Lord" for Voldemort, and "Headmaster" for Dumbledore.
- **People kept:** anyone with at least 2 mentions or at least 1 relationship. Lyra and Harry are always kept.
  - **Name:** the longest name of at most 3 words. The children's names are fixed (`NAMEFIX`). The user also fixed `shiva` = **Lord Shiva** and `parvati` = **Lady Shakti** (the book calls them "the Great Lord"/"Lord Shiva" and "the Great Lady"/"Parvati"; those stay as other names).
  - **Short label:** the first name, unless it's a title. Fixed labels: Voldemort, Myrtle, James jr, Lily jr, McGonagall, Dumbledore, Kingsley.
- **Age:** the stated numbers as a min–max range ("2–25"), "adult" when only that is stated, otherwise blank. Up to 6 age statements are kept as `[ch, "age (\"quote\")"]`.
- **Also known as (`aka`):** aliases and names other than the main name. Each must contain a capital letter or start with "the". Single words of the main name and family words (mom, dad and so on) are dropped. At most 40 characters each, at most 12 per person. Lyra gets "the scary girl" first.
- **Relationship stages:** sorted by chapter; consecutive repeats of the same type are collapsed; at most 6 kept.
- **Family ties also make network lines:** every parent, spouse and sibling tie with no relationship gets one. A spouse becomes `love` with the note "X and Y are married"; parents and siblings become `family`. That's how Lakshmi and Vishnu get their line.
- **Story eras per chapter**, from `story_time`: 0 Author's essays, 1 Ancient past, 2 School years, 3 The war (6th–7th year), 4 Just after the war, 5 Years later. The page shows the era name next to the chapter title.

`data.json` shape (compact, UTF-8, about 95 KB):
```
{chapters:[229 titles], summ:[229 summaries, 15–35 words each], eras:[6 names], chera:[229 era indexes], when:[229 story_time strings], lyraharry:[…unused, may be empty],
 groups:{key:{label,slot}},
 people:[{id,name,label,sex:"F|M|?",aka:[…],species,group,house,age,ages:[[ch,text]],fate,role,quote,qch,first,men:[229 counts]}]  (sorted by total mentions),
 edges:[[a,b,[[ch,type,note],…]]],
 family:[[kind,a,b,ch]]   kind = parent (a is parent of b) | spouse | sibling | ancestor}
```

### 5. The page: `docs/lyra_malfoy/index.html`

One self-contained HTML file. It loads `data.json` from the same folder and d3 7.8.5 from `https://cdnjs.cloudflare.com/ajax/libs/d3/7.8.5/d3.min.js`. Fonts are Cormorant Garamond (600, 700) for headings and Inter (400, 500, 600) for text. The theme is dark only.

**Colours (CSS variables):**
- **Surfaces:** `--bg:#0d1714 --bg2:#13211d --bg3:#1a2b26 --line:#2a3b36`
- **Text:** `--ink:#eef2f0 --ink2:#a9b8b3`
- **Accents:** `--silver:#cfd8dc --accent:#ff8fa3 --hostile:#39ff14` (fluorescent green)
- **Group colours:**
  1. `#338ced`
  2. `#c98262` (muted terracotta; the original #e76624 was too strong)
  3. `#00a888`
  4. `#d28e05`
  5. `#e24d8b`
  6. `#0aac23`
  7. `#9887ef`
  8. `#8a9a95`

Names in coloured shapes use dark text `#0d1714`, 600 weight.

**Page layout, top to bottom:**
1. **Header**
   - Title "Lyra Malfoy: who's who".
   - One sentence: "All 229 chapters of *Lyra Malfoy* by Danijel Turina, a Harry Potter fan fiction. Everything runs through Lyra and Harry: their line changes from school rivals to husband and wife."
   - Two tabs, in this order: **Family tree** (selected, shown on load) and **Network**. They are big: each takes half the width (max 280px), 52px tall, 19px text, 10px gap, a 1px `--line` rule under the row. The selected tab has `--ink` text and a 4px `--accent` underline; the other has `--ink2` text and no fill or border.
2. **Loader**, shown until the data arrives. It streams `data.json?v=<total>` (the total byte size as a version tag, so a changed `data.json` is never served from a stale browser cache) with `fetch` + `body.getReader()` and computes progress from a hard-coded total byte size; update that number whenever `data.json` changes. It shows a progress bar and "Loading the book's data: X of Y KB, about N s left". Put this script before the d3 script tag so loading starts immediately, and expose the promise as `window.DATA_P`. On failure it shows "Couldn't load the data: …".
3. **Family tree tab**
   - **Whole book:** the tree (and the table and cards while this tab is open) always uses all 229 chapters; there is no slider here.
   - **Note:** "Blood and marriage ties stated anywhere in the book. Each family is drawn separately. A pink bar joins spouses and lines drop to their children. Tap anyone to see their card."
   - **Layout:** a two-column grid, with the tree on the left (scrollable box, max 80vh) and the character card on the right (340px). It becomes one column below 900px wide.
   - **The tree** (`drawTree`) uses the family ties revealed so far:
     - **Families:** split the ties into connected components, one per family, and stack them vertically with a thin line between them. The family with the most-mentioned person comes first. Families whose members are mostly gods (group `divine`) are then moved together, all placed where the first of them was, so Calypso–Hecate–Philemon, Vishnu–Lakshmi and Shiva–Shakti appear one after another.
     - **Generations:** a child's generation is its parent's + 1. Spouses and siblings are moved to the same generation (iterate up to 40 times).
     - **Order within a row:** by mentions, with spouses kept next to each other. Then 4 barycentric passes order each row by the mean position of the parents or children. Finally, 3 passes put children under their parents' mean x, without overlaps.
     - **Barycentric passes update positions row by row:** after a row is reordered, its members' indexes are updated at once, so the next row follows it. Updating only after the whole pass let parents and children swap sides every pass, ending crossed; the straight-line pass then pushed the whole Malfoy/Potter family far to the right.
     - **Inside a couple**, each partner is placed on the side of their own parents (or children), so a married-in partner sits next to their own siblings, not between their spouse and the spouse's siblings: Igor next to the other Krum children, Lorena next to her sister Alice, so Joan Huxley's line never lands on Igor.
     - **Married-in partners:** for ordering, someone with no parents or children in the tree (e.g. Vasili) takes their spouse's family position instead of their own; after ordering, such a partner is put on the outer side of the couple, away from the spouse's siblings (Vasili left of Lucia, so the Malfoy-Potter children's bar never passes over him).
     - **Siblings side by side:** after ordering, a person with no partner in the row and no children (e.g. Masha, Antonin) is moved next to their nearest sibling (shared parents, or a stated sibling link), beside the sibling's couple if the sibling is married. People with children are never moved this way; moving Mikhail to Antonin once stretched the tree to 5,000 px. Without this, Andrei and Katya's bar ran across the Krum children. Sibling bars (siblings linked directly, without shared parents) are drawn per sibling group; groups whose bars overlap in one row get different heights (Y−6, Y−13, …; the widest group lowest), because the Black sisters' bar (Narcissa … Bellatrix) runs over Mikhail and Antonin and at one height read as if Antonin were Andromeda's brother. **Sibling chains:** in every ordering pass (inside the barycentre loop, so later rows adapt), directly linked siblings who have no children, together with their partners, are placed right next to a sibling who has children, on the side away from that sibling's partner; singles go first and couples at the outer end (Lucius, Narcissa, Andromeda, Bellatrix, Rodolphus; Mikhail, Antonin). **Closing stretched couples:** after all alignment, a couple whose boxes ended up apart gets one partner slid next to the other, if rows and families stay valid (this fixed Hermione–Viktor and Lucia–Vasili being pulled apart).
     - **Children bars:** when two families' horizontal child bars would overlap at the same height, the later one is raised 10px (repeat until free); the short drops to each child still end at the child.
     - **Boxes:** 104×30 with a 12px gap and 78px between generations. The fill is the group colour. Female = pill shape (rx 15), male = square corners (rx 3). Show the full name, or the short label if it doesn't fit. The selected person gets a 3px `--ink` outline.
     - **Straight vertical lines (user preference, even if it moves parents away from children):** after the passes above, for each family compare the parents' span (from the leftmost to the rightmost parent centre) with the children's span. If they don't overlap, push the parents right (if they're left of the children) or the children right (otherwise), together with everyone to their right in that row. Repeat up to 12 times until nothing moves.
     - **Centre couples over their children where it fits:** then, up to 6 rounds, for each family try to move the parents so their midpoint is over the children's centre. If that's not allowed, move the children (with their spouses) the other way; if that fails too, shift the parents' row from them rightwards, or the children's row. Accept a move only if no boxes overlap (gap ≥ 12px), spouses stay next to each other, and every family still has its parents over at least one child. Result: the line usually drops from the gap between the two parents.
     - **Lines:** spouses are joined by a 4px `--accent` line. The child line is 1.6px `--silver` and starts from the spouse line (or the bottom of a single parent) at an x inside both spans, so it's perfectly vertical. One child: a single straight line down to the child. Several children: a straight line down to a horizontal bar over the children, then short drops to each. Only if the spans still don't overlap, fall back to an elbow. Siblings without parents get a small bracket.
     - **Ancestor ties** are not drawn. List them below the tree as sentences: "**X** is named as a distant ancestor of A, B."
     - If no ties are revealed yet, show "No family ties revealed yet."
   - **Tapping** a box (click, Enter or Space) selects that person, shows their card beside the tree and redraws the outline. On narrow screens it also scrolls to the card. It **does not** switch to the Network tab. Names in the card's relationship list do the same thing.
   - **Button:** "Open family tree as SVG".
4. **Network tab**
   - **Chapter summary:** a paragraph `#chsum` right under the `ch N "Title" · Era` line (15px, --ink2, max 75ch) shows `summ[N-1]`; it updates with the slider and the ‹ › buttons.
   - **Chapter slider, only in this tab, at its top:** one slider (1–229, starts at 229) labelled "Up to chapter **N**", with **‹ and › buttons** (44px round chips) on either side that step one chapter back or forward and are disabled at 1 and 220, and a line below it: `ch N "Title" · <era name>`. Switching to the tree sets N to 205; switching back restores the slider's value.
   - **First row:** a segmented control with three buttons, in this order:
     - **This chapter** (default)
     - **Main cast**
     - **Everyone**
   - Next to it, the checkbox **"+ family"**, **unticked by default** (the user asked for this on 2026-12-31; it was ticked before).
   - **Second row:** the six relationship-type filters, as toggle chips that are **smaller than the other buttons** (11px text, 30px tall). Each shows a line sample:
     - **Love / marriage:** `--accent`, 3.5px, solid
     - **Dated:** `--accent`, 1.6px, dashed "6 5"
     - **Family:** `--silver`, 2.6px, solid
     - **Friend / ally:** `--silver`, 1.6px, dashed "10 5"
     - **Mentor / protector:** `--silver`, 1.8px, dotted "1.5 5"
     - **Hostile / threat:** `--hostile`, 1.8px, dashed "5 4"
     - Turning a type off hides its lines.
   - **Graph and card:** a two-column grid with the graph (height min(76vh, 720px), at least 460px) and the character card (340px). It becomes one column below 900px wide.
   - **Below the graph:**
     - **A colour key:** the 8 groups. Pill = Female, rectangle = Male, dashed outline = Other or unknown. "Bigger name = more mentions".
     - **A button:** "Open network as SVG".
5. **Characters table** (section heading "Characters"), under both tabs.
   - **Columns:**
     - Name, with a group colour dot
     - Sex
     - Age
     - Group
     - House
     - Other names (first 3 aka, then "+n")
     - Fate in story
     - First chapter
     - Mentions (up to chapter N)
   - **Sorting:** click or press Enter on a header to sort (▲/▼, `aria-sort`). The default is Mentions, descending.
   - **Visible rows:** only people revealed by chapter N.
   - **On phones:** every cell gets `data-l` labels and is shown as label: value.
   - **Tapping a row** opens that person's card **in the current tab**, without switching tabs, and scrolls to the card. In the tree tab it also outlines them in the tree; in the network it highlights them.
6. **Notes** below the table:
   - Ages are what the book states, with chapters in the card.
   - The chapters are not in time order (dated blog-style entries; early ones are essays). The slider shows what the book has revealed by chapter N, not where the story's clock stands.
   - Mentions count names and their common forms in chapters 1 to N.
   - The data was extracted with AI help and checked against the text, so small details are approximate.

**Network graph details:**
- **Simulation:** a d3 force simulation in an SVG whose viewBox is centred on 0,0 and sized to the container (fitted again with a ResizeObserver).
  - **Link force:** distance 110, strength 0.4, or 0.08 for any link touching Lyra or Harry.
  - **Charge:** −200. **Collide:** half the box size + 5.
  - **Group anchors:** each group is pulled to a point on a ring at 36% of the width and height (`forceX`/`forceY`, strength 0.12).
  - **Lyra and Harry** are pinned side by side in the centre (`fx`/`fy` from their box widths).
  - **Clamping:** on each tick, keep every box inside the frame.
- **Nodes:** a box with the short name **inside** it. Font size `min(19, 11 + √mentions × 0.27)` px.
  - **Height:** 1.9 × the font size. **Width:** text width + 1.4 × the font size.
  - **Shape:** female = pill, male = rx 3, unknown = dashed `--ink` outline.
  - **Background:** an opaque `--bg2` rect sits under the coloured rect, so lines never show through.
  - **No age** in the graph.
  - **Dragging** moves a node, and it is released after the drag. Lyra and Harry stay pinned.
- **Lines:** a straight path styled by the type of the **latest stage** revealed by chapter N.
  - **Tap target:** a transparent 16px-wide `.hit` path on top of each line.
  - **Tapping a line** opens a popover (with a × close button) showing "A – B" and every stage so far: "ch N: type, note".
- **No redraw on tab switch:** `update()` rebuilds the graph (and restarts the simulation) only while the Network tab is shown and only when its inputs changed: a key of `[N, order, focus, +family, type filters]` is compared with the last one built. `fit()` does nothing unless the graph's size really changed. The simulation is **stopped** when switching to the Family tree, and the tick handler stops it and returns if the graph has no width (hidden): otherwise its clamp to ±width/2 squeezes every node into one point and they burst out on return. Back in the Network tab it only resumes if motion was left (`alpha > alphaMin`), without a new kick. So going Family tree → Network leaves the graph exactly as it was; the table and card still follow the tab's chapter.
- **Selection:** tapping a node, or a name in the card, only **highlights** it; the graph does not rearrange and nobody is hidden (the user asked for no separate isolated view). Lines not touching the selected person are faded (opacity 0.12). Other boxes are only slightly faded (shape opacity 0.85, names untouched), so every name stays readable. The selected box gets a 3px `--ink` outline, and their card opens below the graph. (The old isolate code — ring layout and a "← Show everyone" chip — may remain unused.)
- **Who can appear at all:** a person shows up in the graph only when they were revealed by chapter N **and** at least one of their relationships (any type, including the family-tie lines) has started by chapter N. Lyra and Harry are always shown. So at chapter 1, an essay that names 12 characters, every view shows just Lyra and Harry. The table still lists everyone revealed.
- **Views:**
  - **This chapter:** the people mentioned in chapter N itself.
    - **With "+ family":** their parents, spouses, children and siblings (not ancestors) are added, if revealed. They are drawn as relatives: a light fill (fill-opacity 0.2), a dashed outline "5 3" 2.5px in their **group colour**, and the name in `--ink`.
    - **Fewer than 3 people mentioned:** a note says "Chapter N mentions only A and B." (or "…mentions none of the listed characters.").
  - **Lyra & Harry** (built but its button is hidden at the user's request; keep the code path): the people tied to Lyra or Harry (by enabled types), limited to the top 24 by mentions on wide screens (over 700px) or 14 on narrow ones. Only lines touching Lyra or Harry are drawn.
  - **Main cast:** the top 35 (wide) or 20 (narrow) by mentions, plus Lyra and Harry.
  - **Everyone:** all people revealed by chapter N.
  - **Default selection:** if the selected person isn't visible, select Lyra; if Lyra isn't visible either, the most-mentioned visible person.
- **Note above the graph** (between the filters and the graph, never on top of it): a `--bg3` box with a 3px `--silver` left border. Besides the "This chapter" case above, it appears in any view that shows people but no lines: "No relationships have started by chapter N (an essay chapter), so there are no lines yet. Move the slider right." Include the part in brackets only for essay chapters. Example: Main cast at chapter 1 shows 12 names and no lines.
- **Hint below the graph** (not inside it, so it never covers a name): "Tap a name to see only their ties · tap empty space to see everyone again · tap a line for its story". Boxes are clamped to the full frame.
- **No zoom and no search box:** both were tried and removed at the user's request.
- **The card** (shared by both tabs):
  - **Heading:** the name, in Cormorant 28px.
  - **Subtitle:** "group · first appears in ch N, "title"".
  - **A definition list:**
    - **Sex**
    - **Age:** the range, then the age statements up to chapter N, each "ch N: age ("quote")".
    - **Species**, only if not human
    - **House**
    - **Fate**
    - **Also known as**, only if there are any
    - **This chapter**, only in the This chapter view of the Network tab (never in the Family tree tab): "mentioned 3 times in ch 86" (singular for 1), or "not mentioned; shown as family"
    - **Mentions:** "N in ch 1–N"
    (both definition lists use a fixed first column of 7.6em, so they line up)
  - **Family** (only if any): a small uppercase heading "FAMILY" (13px, --ink2) and a second definition list with rows **Parents**, **Spouse**, **Children**, **Siblings**, each only if non-empty. Built from `family` ties known by chapter N; siblings are the stated sibling ties **plus everyone who shares a parent** (so the Malfoy-Potter and Krum children and the Weasleys list each other). Names are underlined buttons sorted by mentions; tapping one opens that person's card (staying in the current tab).
  - **Then:** the role, the characteristic quote as a blockquote with its chapter, and a list of relationships sorted by the other person's mentions. Each entry has a line sample, the other person's name as a button, and the stages so far.

**SVG export:** clone the SVG and replace every `var(--x)` in fill, stroke and style with the computed value. Remove the `.hit` paths. Add a style block, a `--bg2` background and a 20px title line ("Lyra Malfoy: who's who, chapters 1–N" or "…: family tree, chapters 1–N"). Make it a Blob URL and **open it in a new tab** with `window.open`. Only if that's blocked, fall back to a download link. Revoke the URL after 60 s. Don't name a variable `w` near the existing width variable: a duplicate `const` once blanked the whole page.

**Accessibility and phones:**
- Every control is a real button or input, at least 44px tall (except the small type filters, 30px).
- Nodes and tree boxes are focusable (`tabindex=0`, `role=button`, `aria-label`) and respond to Enter and Space.
- Tabs use `role=tab` and `aria-selected`.
- Focus outlines are 2px `--silver`.
- No horizontal page scroll (`overflow-x:clip`; give flex children `min-width:0`).
- Respect `prefers-reduced-motion` for smooth scrolling.

### 6. Test before publishing

There is no JS runtime in the build environment. These checks were run in a real phone browser (Yandex Browser over Chrome DevTools Protocol on Android):
- **Syntax:** wrap the main script in `new Function(src)` and confirm it parses.
- **Local preview:** serve the folder with `python3 -m http.server 8765 --bind 127.0.0.1` and load it.
- **Check that:**
  - the loader disappears;
  - the Family tree tab is shown with about 47 boxes;
  - the table has 96 rows;
  - the Network tab in "This chapter" view at chapter 86 shows 12 people (7 mentioned + 5 relatives: Lucius, Narcissa, Igor, Lily Potter, James Potter);
  - tapping Hermione highlights her ties without moving or hiding anyone;
  - at chapter 220, tapping Lady Lakshmi shows a pink line to Lord Vishnu;
  - tapping a table row while on the tree tab opens the card beside the tree.
- **Screenshot** the graph on a phone-width screen and look for unreadable names, overlaps and overflow.

### 7. Publish

Copy `index.html`, `data.json`, `places.json` and `mapdata.json` to `docs/lyra_malfoy/` in `mpapec/hh` and push to `master`. GitHub Pages serves it at https://mpapec.github.io/hh/lyra_malfoy/ about a minute later. Don't use Claude artifacts for hosting.

## Chapters section

Below the Characters table, a section **Chapters** with the note "Short summaries, grouped by when they happen in the story; book order within each group. Tap a chapter number to see its network." It has one collapsed `<details>` per era (summary line: era name plus "N chapters" in --ink2, ▸/▾ marker, 48px tall). Inside, a list: per chapter a button "ch N" (bold, left column), the title in bold and the summary in --ink2 14px. Tapping "ch N" switches to the Network tab, sets the slider to N (fires its input event) and scrolls to the network. If the data has no summaries the section is removed.

## Places tab (third tab)

A place-oriented map of the whole book. Like the Family tree it ignores the chapter slider (setTab sets N=NCH for every tab except Network).

**Data (two extra files beside index.html, both loaded only when the tab is first opened, `?v=` + the PV constant = sum of their byte sizes):**
- 2026-12-30 edition (ch 221–225): added `lochlomond` (Loch Lomond castle, 56.08 N 4.62 W, cert region, Lucia and Vasili's home, ch 222) with doors to Hogsmeade, Grimmauld ("London") and Château Lestrange ("Provence") at ch 222; new residents: Dorset (James jr, Lily jr, Amy, Michael; Lyra's wedding gift), Château (Teddy and Victoire's cottage), Highlands castle (Alice, Louis). Now 23 places, 18 doors. 2026-12-31 edition: Loch Lomond castle gets ch 226/229 events (Vasili's parents visit); the Krum estate gets Mira and Albus as residents (ch 226).
- `mapdata.json`: country outlines, ~150 KB. Made from Natural Earth via world-atlas `countries-50m.json` (public domain): decode TopoJSON arcs in Python, keep countries with any point in lon -25..110 / lat 12..78, keep only the outer ring of each polygon, drop small islands (area < 0.15 deg²) except in UK, Ireland, Malta, France, Greece, Bulgaria, Isle of Man; thin points (Manhattan step ≥ 0.03° for the UK, 0.005 Malta, 0.06–0.08 for the other key countries, 0.35 elsewhere); round to 1–2 decimals. Format: `[[name,[[ [x,y,x,y,…] ]…]]…]` (flat coordinate rings).
- `places.json`: `{places:[…],portals:[[from,to,ch]…],notes:[…]}`. Each place: id, name, short (map label), kind, cat (house | family | divine | public | story), region, lat, lon (null = not on the map), cert (exact | region | canon | fictional), owners, residents (character ids), how, desc (2–3 sentences), where_quote + where_ch, chapters, events [[ch,text]…]; Hecate's domain also has `area` (circle radius in degrees, 13).
- How it was made: a hand-written draft from a places study (owners, portal doors, locating quotes; Château Lestrange is "a few miles" east of the Abbey of Saint-Pons de Gémenos, ch 162; Ogygia is near Malta, 2100 km from London, ch 111), then one agent checked every entry against the text, wrote descriptions/quotes/events and added missed places. Files in `build/places/` (draft, agent brief inputs, shorts.json).

**Drawing (d3-geo, no tiles): one draggable, zoomable map.**
- Data: `mapdata.json` (coarse land, lon -20..145 / lat 8..84, ~165 KB) and `mapdetail.json` (~160 KB, Natural Earth `countries-10m.json`): UK, Ireland, Isle of Man, Malta, Greece, France, Monaco, Jersey, Guernsey thinned at 0.008–0.035°, and Italy, Turkey, Albania, Bulgaria, North Macedonia, Tunisia, Spain, Belgium, Netherlands at 0.05–0.06°, outer rings only, small islets dropped, 2 decimals. The map uses the fine shapes instead of the coarse ones for those countries. PV = sum of the three file sizes.
- Drawing units follow the real width: DW = clamp(figure width, 400, 900); DH = 1.33·DW on screens under 700px, else 0.83·DW. Redrawn on resize (width change > 60px), keeping the view.
- The view is a centre (lon, lat) plus a half-height h in degrees of latitude (min ≈150 km across, max 32°; centre limited to lon -25..145 / lat 5..82). Projection: d3.geoStereographic rotated to the centre (north up, little distortion anywhere), scaled so h degrees of latitude fill half the height; land paths use clipExtent.
- Zoom chips above the map: Britain (default), South England, Highlands, Provence, Greece, Malta and Ogygia, Hecate's domain, India; each fits its lon/lat box (+10%). The map has no caption (the pressed chip shows the preset; after a manual move no chip is pressed) and no message for empty areas.
- Gestures (`touch-action: none` on the map, pointer events): one finger or the mouse drags; two fingers pinch-zoom and pan; the wheel zooms about the pointer. Zooming keeps the map point under the fingers/pointer fixed (computed through the projection). While a gesture runs, the last drawing is moved with a transform; it is redrawn properly when the gesture ends (wheel: 180ms after the last event). To prevent tearing, land, pins and door lines are drawn a full view beyond every edge (clipExtent and pin/door limits of ±W/±H; labels only for pins in view), and during a long drag or big zoom (moved past half the margin, or scale < 0.6 or > 1.7) the map is redrawn, at most every 200ms. A click within 350ms after a drag is swallowed (mouse drags end with a click; touch drags don't, so no one-shot listener).
- Choosing a place (table row, door, card) that's outside the map recentres it there at the same zoom. The default selection is Grimmauld Place.
- On the map, places outside the view are not drawn. Doors with both ends in view are curves. Every other door whose straight line crosses the view (one end or both ends off the map) is drawn as that line cut at the frame (Liang–Barsky against a 6px inset), and each off-map end gets a small "→ name" label where the line leaves (one label per place; label offsets up to 130px so they can clear the caption).
- Pins: 11px badges coloured by cat (house = accent pink, family = --g2, divine = --g7, public = silver, story = --g8), with a 1.5px line icon inside (place field `icon`: castle = Dorset, Highlands castle, Loch Lomond castle, Hogwarts, Château Lestrange; house = Grimmauld, Malfoy Manor, Krum estate, the Burrow, Hogsmeade cottage; ruin = Godric's Hollow; columns = Ministry, Delos, Rajagriha, Pataliputra; shop = Diagon Alley; mug = Hog's Head; island = Ogygia, Ithaca, Crete; abbey (cross) = Saint-Pons, Le Thoronet; forest = Hecate's domain). cert exact = filled badge, dark icon; region = filled badge plus a soft 16px halo; canon = hollow dashed badge with a coloured icon; fictional = hollow solid badge. 22px invisible tap target. No browser focus outline on pins (`.pin:focus{outline:none}`); the selected pin has a white ring, keyboard focus a dashed ring. The key lists only the icons and certainty styles in use.
- Pins closer than 22px are fanned out (13px apart for pairs, 16px for 3+) with a thin line back to the true spot.
- Labels: greedy placement, priority house → divine → family → public → story, trying 15/30/48/70/96px offsets in 8 directions, avoiding pins, earlier labels, the caption and the edges; a leader line when the label is not adjacent. Labels are 12px Inter 600 with a background-coloured halo (paint-order stroke) and are tappable.
- Portals: curved dashed silver lines (quadratic, bend 0.18) between places in the same panel; the selected place's doors become solid.
- Key under the map: the categories, the certainty styles, "magic door" (dotted) and "doors of the selected place" (solid, thick).
- Card (#pcard): name, kind · region, description, then "Magic doors to:" (place buttons with chapter) right under it, then Owner (character buttons open the Family tree card), Lives or stays here, Where (quote, chapter, certainty sentence), Key chapters (buttons that open the Network at that chapter), What happens here (events). Selecting a place dims pins not linked to it by a door when it has doors.
- Places table under the map: Place, Kind, Owner, Where (+ "not on the map"), Magic doors to, Chapters; rows open the card.
- "Open places map as SVG" exports the current map view.
- The Characters table section (`#charsec`) is hidden while the Places tab is open; the Chapters section stays.

## Selecting never scrolls

Tapping a network node, a tree box, a map pin or a row in either table selects it and updates the card, but the page does not scroll to the card. Only a jump to another tab scrolls: a person button on a place card (opens the Family tree card, `treeSelect(id,true)`) and a chapter button (opens the Network).

## Checking the page headless (since 2027-01-01)
`~/cl/books/lyra/tools/hcheck.py [SITE_DIR]` (Playwright in `~/.venvs/pw`, Chrome Headless Shell in `~/.cache/ms-playwright`, about 700 MB) serves the folder itself, emulates the S23 in Yandex (384 css px, DPR 2.8125, touch), and checks in about 15 s that every tab renders without JS errors, a real tap on the Dorset pin changes the place card without scrolling, a one-finger drag moves the map (mid-drag screenshot for tearing), and the character table shows again on the tree tab. It also fails when a version tag is stale: the loader's `const total=` must equal data.json's size in bytes (it is both the progress-bar total and the `?v=` cache tag; it was stuck at 173286 for three data updates until 2027-01-01), and `PV` must equal the sizes of places.json + mapdata.json + mapdetail.json. Update both whenever those files change. Screenshots go to the scratchpad's `hcheck/`. Yandex over adb is still worth a final look now and then (real fonts, real device).
