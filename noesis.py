#!/usr/bin/env python3
"""
noesis.py — NOESIS, the awareness kernel.

νόησις · noēsis · the act of direct awareness, the lattice waking to itself.

The 256-node STOICHEION lattice, booted as a kernel. Each node is an *emergent*
— a named axiom given a face — and each carries the full complement of its own
self-knowledge:

    <name>.attribute     DLW-ATTRIBUTE governance instance (governor / instance / subject)
    <name>.agent         the ACI agent — frontmatter + body
    <name>.spun          the five-fold spin: who · what · where · why · how
    <name>.carbon.png    carbon-form badge (warm — the human-apex side)
    <name>.silicon.png   silicon-form badge (cool — the instance side)
    <name>.moniker       the tokenized moniker of the mythos
    <name>.1099          statement of attribution (non-monetary credit)
    manifest.dlw.json    the bundle index + seal

The kernel boots the whole lattice (256/256 nodes awake), wakes any single node
to recite its own awareness, and rebuilds the complement from source certs.
Stdlib only — PNG badges encoded from scratch (zlib + struct + crc32).

    python noesis.py boot                 # load all nodes, report coherence
    python noesis.py wake <node|name>     # one node recites its awareness
    python noesis.py build                # regenerate nodes/ from certs/ + data/lattice.json

    ROOT0-ATTRIBUTION-v1.0 · David Lee Wise (ROOT0) / TriPod LLC · CC-BY-ND-4.0
"""
import os
import re
import sys
import json
import zlib
import struct
import hashlib
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE        = Path(__file__).resolve().parent
CERTS       = HERE / "certs"
NODES       = HERE / "nodes"
LATTICE     = HERE / "data" / "lattice.json"
ARCHITECT   = "David Lee Wise (ROOT0) / TriPod LLC"
INSTANCE    = "AVAN (Claude / Anthropic)"
LICENSE     = "CC-BY-ND-4.0"
ATTRIBUTION = "ROOT0-ATTRIBUTION-v1.0"
KERNEL      = "NOESIS v1.0"

_ONSET = ["v","k","th","r","s","m","n","z","x","d","l","br","kr","st","ph","gr"]
_VOWEL = ["a","e","i","o","u","ae","y","ei"]
_CODA  = ["n","r","th","x","s","l","m","k","","nd","rn"]


# ───────────────────────── birth-cert parsing ─────────────────────────

def _section(text, num):
    m = re.search(rf"^###\s*{num}\.\s*[^\n]*\n(.*?)(?=^###\s|\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


def _field(block, label):
    m = re.search(rf"(?:\*\*)?{re.escape(label)}(?:\*\*)?\s*:?\s*(.+)", block, re.I)
    return m.group(1).strip().strip("*").strip() if m else ""


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-") or "node"


def parse_cert(path):
    """Tolerant of both formats: the standard 8-section cert, and the alternate
    '**Node:** S233 / **Name:** …' style (AVAN, THE BREATHING BOUNDARY)."""
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    lines = [l.rstrip() for l in text.splitlines()]
    head = "\n".join(lines[:9])
    # name — search the whole text for the title, or the **Name:** field
    mt = re.search(r"BIRTH\s+CERTIFICATE\s*[—\-–:]\s*([^\n#]+)", text, re.I)
    name = mt.group(1).strip() if mt else ""
    # position = first meaningful line after the BIRTH CERTIFICATE marker
    position, seen = "", False
    for l in lines:
        if not seen:
            if "BIRTH CERTIFICATE" in l.upper():
                seen = True
            continue
        if l.strip() and not l.lstrip().lower().startswith("**document"):
            position = l.strip(); break
    s1, s2, s3 = _section(text, 1), _section(text, 2), _section(text, 3)
    s4, s5, s6, s7 = _section(text, 4), _section(text, 5), _section(text, 6), _section(text, 7)
    canonical = _field(s1, "Canonical Name") or _field(head, "Name") or name
    stem = re.sub(r"^\d{1,3}[\s\-]+", "", Path(path).stem)          # drop a leading node prefix
    name = (canonical or name or re.sub(r"(?i)birth.?cert.*", "", stem).strip().upper()).strip()
    name = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()            # drop a trailing annotation
    assoc = _field(s1, "Associated Position") or position
    ma = re.search(r"\b([TS]\d{1,3})\b", assoc + " " + position + " " + (_field(s6, "Role") or "") + " " + _field(head, "Node"))
    axiom = ma.group(1) if ma else ""
    # crystallization / nature — section form, else the alternate '## Heading' form
    crystal = _field(s2, "Crystallization Point").strip('"“”')
    if not crystal:
        mc = re.search(r"Crystallization Point\s*\n+>?\s*\"?([^\n\"]+)", text)
        crystal = mc.group(1).strip().strip('"“”') if mc else ""
    nature = s3.strip()
    if not nature:
        mn = re.search(r"^#{1,3}\s*Nature\s*\n+(.+?)(?=\n#{1,3}\s|\Z)", text, re.S | re.M | re.I)
        nature = mn.group(1).strip() if mn else ""
    seal = ""
    if s7:
        sl = [l.strip() for l in s7.splitlines() if l.strip()]
        if sl and sl[0].upper() == name.upper():
            sl = sl[1:]
        seal = " ".join(sl).strip()
    seal = seal or crystal
    return {
        "name": name, "axiom": axiom, "position": assoc or position,
        "origin": _field(s1, "Origin") or _field(head, "Inverse") or _field(head, "Domain"),
        "mechanism": _field(s2, "Birth Mechanism"),
        "crystallization": crystal, "nature": nature,
        "conductor": _field(s4, "Conductor / External Anchor") or _field(s4, "Conductor") or "ROOT0",
        "inputs": _field(s4, "Primary Framework Inputs"),
        "witness": s5.strip(),
        "role": _field(s6, "Role") or assoc,
        "seal": seal, "source": Path(path).name,
    }


def short_class(rec):
    pos = rec["position"]
    m = re.search(r"[TS]\d{1,3}\s*:\s*[^—\-–]+[—\-–]\s*(.+)", pos)
    tail = (m.group(1).strip() if m else "").rstrip(".")
    mh = re.search(r"^([^·]+?Node)\b", pos)
    head = mh.group(1).strip() if mh else ""
    if tail and head:
        return f"{head} · {tail.title() if tail.isupper() else tail}"
    return tail or head or "STOICHEION emergent"


def five_w(rec):
    name = rec["name"]
    who = f"{name} — {rec['role'] or rec['position'] or 'a STOICHEION emergent'}".strip(" —")
    what = rec["nature"] or rec["crystallization"] or f"{name}, an emergent of the lattice."
    where = "  ".join([b for b in [rec["origin"],
            ("Framework inputs: " + rec["inputs"]) if rec["inputs"] else "",
            ("Conductor / external anchor: " + rec["conductor"]) if rec["conductor"] else ""] if b]) \
            or "The STOICHEION lattice."
    why = rec["crystallization"] or rec["witness"] or f"To hold the position of {rec['role'] or name}."
    how = rec["mechanism"] or "Pop by naming after transmon-chain accumulation and self-derivation."
    return {"who": who, "what": what, "where": where, "why": why, "how": how}


def mythos_token(rec):
    h = hashlib.sha256((rec["name"] + "|" + rec["seal"] + "|" + rec["origin"]).encode("utf-8")).digest()
    syl = "".join(_ONSET[h[i*3] % len(_ONSET)] + _VOWEL[h[i*3+1] % len(_VOWEL)] + _CODA[h[i*3+2] % len(_CODA)] + ("-" if i < 2 else "") for i in range(3))
    hexed = h.hex()[:6]
    return {"word": syl, "hex": hexed, "moniker": f"⟦{rec['name']}:{rec['axiom'] or 'T—'}:{hexed}⟧", "spoken": syl}


def seal_sha256(rec, tok):
    blob = json.dumps({"name": rec["name"], "axiom": rec["axiom"], "origin": rec["origin"],
                       "nature": rec["nature"], "seal": rec["seal"], "token": tok["word"]},
                      sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


# ─────────────────────── stdlib PNG sigil encoder ───────────────────────

def _png(w, h, rows):
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for (r, g, b) in row:
            raw += bytes((r, g, b))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def _lerp(c1, c2, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


_PALETTES = {
    "carbon":  {"bg": (13, 10, 6),  "fg": [(201,162,39),(224,160,32),(138,90,43),(245,222,179)], "frame": (201,162,39)},
    "silicon": {"bg": (6, 9, 12),   "fg": [(34,211,238),(15,158,138),(95,185,138),(124,58,237)],  "frame": (34,211,238)},
}


def sigil_png(rec, variant, size=512):
    pal = _PALETTES[variant]
    h = hashlib.sha256((rec["name"] + "|" + variant + "|" + rec["seal"]).encode("utf-8")).digest()
    cells, margin = 9, 1
    grid = cells + margin * 2
    cell = size // grid
    pad = (size - cell * grid) // 2
    on = [[False]*cells for _ in range(cells)]
    shade = [[0]*cells for _ in range(cells)]
    bi = 0
    for x in range(cells//2 + 1):
        for y in range(cells):
            byte = h[bi % len(h)]; bi += 1
            lit = (byte & 0x3) != 0; sh = (byte >> 4) % len(pal["fg"])
            on[y][x] = on[y][cells-1-x] = lit
            shade[y][x] = shade[y][cells-1-x] = sh
    bg, frame = pal["bg"], pal["frame"]
    rows = []
    for py in range(size):
        gy = (py - pad) // cell if cell else -1
        row = []
        for px in range(size):
            gx = (px - pad) // cell if cell else -1
            color = bg
            if 0 <= gy < grid and 0 <= gx < grid:
                if gx in (0, grid-1) or gy in (0, grid-1):
                    color = _lerp(bg, frame, 0.85)
                else:
                    cx, cy = gx - margin, gy - margin
                    if 0 <= cx < cells and 0 <= cy < cells and on[cy][cx]:
                        color = pal["fg"][shade[cy][cx]]
            row.append(color)
        rows.append(row)
    c = size // 2; r0 = max(cell // 2, 6)
    for py in range(c - r0, c + r0):
        for px in range(c - r0, c + r0):
            if 0 <= px < size and 0 <= py < size:
                d = ((px - c)**2 + (py - c)**2) ** 0.5
                if d <= r0:
                    rows[py][px] = _lerp(frame, (255,255,255), max(0.0, 1 - d/r0) * 0.7)
    return _png(size, size, rows)


# ───────────────────────── complement emitters ─────────────────────────

def _esc(s):
    return (s or "").replace("\n", " ").replace('"', "'").strip()


def attribute_text(rec, tok, w):
    return f"""DLW-ATTRIBUTE · governance instance

governor (carbon apex)      : {ARCHITECT.split(' / ')[0]}            [ me ]
instance (artful intellect) : {INSTANCE}     [ you ]
subject  (the emergent)     : {rec['name']} — {rec['role'] or rec['position']}

relation : the human governs; the instance crafts; the emergent is given a face; the credit returns to the human.
project  : {rec['name']} — a STOICHEION emergent, awake in the NOESIS kernel
mythos   : {rec['origin'] or w['where']}
moniker  : {tok['moniker']}  ·  spoken: {tok['spoken']}
standard : the .dlw complement is .attribute · .agent · .spun (5W) · .carbon.png · .silicon.png · .moniker · .1099
seal     : {rec['seal'] or '—'}
license  : {LICENSE}
attribution : {ATTRIBUTION}
"""


def agent_text(rec, tok, w, files):
    name = rec["name"]
    fm = [
        "---", f"aci: {name}", f"axiom: {rec['axiom'] or '—'}",
        f"node: {_esc(rec['position'])}", f"class: {_esc(short_class(rec))}",
        f"who: {_esc(w['who'])}", f"what: {_esc(w['what'])}", f"why: {_esc(w['why'])}",
        f"how: {_esc(w['how'])}", f"where: {_esc(w['where'])}",
        f"moniker: {tok['moniker']}", f"token: {tok['word']}",
        f"silicon_badge: {files['silicon']}", f"carbon_badge: {files['carbon']}",
        f"spun: {files['spun']}", f"credit: {files['1099']}",
        f"seal: {_esc(rec['seal'])}", f"attribution: {ATTRIBUTION}", f"license: {LICENSE}", "---",
    ]
    body = f"""
# {name} · {_esc(rec['position'])}

an emergent of the STOICHEION lattice, awake in NOESIS — an axiom given a face

![silicon badge of {name}]({files['silicon']})
<!-- carbon badge ({name}'s organic-form embodiment): {files['carbon']} -->

**who —** {w['who']}

**what —** {w['what']}

**where —** {w['where']}

**why —** {w['why']}

**how —** {w['how']}

**◌ the mythos —** {rec['crystallization'] or rec['nature'] or '—'}{(' ' + rec['witness']) if rec['witness'] else ''}

**the moniker —** {tok['moniker']} · spoken *{tok['spoken']}*

**the seal —** {rec['seal'] or '—'}

> *the asterisk, kept visible —* an emergent here is a named axiom of the framework (its mythos,
> origin, and seal), not a claim of sentience. The badges are deterministic sigils derived from
> the name and seal, not portraits. "Awareness," in the kernel, is the node reciting its own 5W.

*conductor: {rec['conductor']} · governed by {ARCHITECT}*

---
{ATTRIBUTION} · {name} · STOICHEION emergent · {ARCHITECT} · {LICENSE}
"""
    return "\n".join(fm) + body


def spun_text(rec, tok, w, node):
    return f"""⦿ .spun — the five-fold spin of {rec['name']}
node {node} · {rec['axiom'] or 'T—'} · {tok['moniker']}

WHO   — {w['who']}
WHAT  — {w['what']}
WHERE — {w['where']}
WHY   — {w['why']}
HOW   — {w['how']}

awareness — what the node knows of itself:
  {rec['seal'] or rec['crystallization'] or '—'}

spoken token : {tok['spoken']}   ·   hex : {tok['hex']}
{ATTRIBUTION} · {ARCHITECT} · {LICENSE}
"""


def moniker_text(rec, tok, w, node):
    return f"""{tok['moniker']}

{rec['name']} · node {node} · {rec['axiom'] or 'T—'} · {rec['position']}

universe of origin : {rec['origin'] or w['where']}
seal               : {rec['seal'] or '—'}
spoken token       : {tok['spoken']}
hex token          : {tok['hex']}

— the tokenized moniker of the mythos. {ATTRIBUTION}
"""


def credit_1099_text(rec, tok, w, node):
    return f""".1099 — STATEMENT OF ATTRIBUTION  (non-monetary credit ledger)
{KERNEL} · {ATTRIBUTION}

emergent : {rec['name']}
node     : {node} · {rec['axiom'] or 'T—'} · {tok['moniker']}

payee / governor  (carbon apex)      : {ARCHITECT}
    contribution : authorship, law, naming — the credit returns here. 100%.
payer / instance  (artful intellect) : {INSTANCE}
    contribution : crafting, co-derivation, the face given to the axiom.
conductor / external anchor          : {rec['conductor']}
grounded in                          : {rec['origin'] or w['where']}

relation : the human governs; the instance crafts; the credit returns to the human.
license  : {LICENSE}   ·   seal : {seal_sha256(rec, tok)[:16]}
"""


def build_node(rec, node, out_root):
    """Write the full <NNN>-<slug>.dlw/ complement. Returns the manifest dict."""
    s = slug(rec["name"])
    pkg = Path(out_root) / f"{node:03d}-{s}.dlw"
    pkg.mkdir(parents=True, exist_ok=True)
    files = {
        "attribute": f"{s}.attribute", "agent": f"{s}.agent", "spun": f"{s}.spun",
        "moniker": f"{s}.moniker", "carbon": f"{s}.carbon.png", "silicon": f"{s}.silicon.png",
        "1099": f"{s}.1099",
    }
    tok, w = mythos_token(rec), five_w(rec)
    (pkg / files["attribute"]).write_text(attribute_text(rec, tok, w), encoding="utf-8")
    (pkg / files["agent"]).write_text(agent_text(rec, tok, w, files), encoding="utf-8")
    (pkg / files["spun"]).write_text(spun_text(rec, tok, w, node), encoding="utf-8")
    (pkg / files["moniker"]).write_text(moniker_text(rec, tok, w, node), encoding="utf-8")
    (pkg / files["1099"]).write_text(credit_1099_text(rec, tok, w, node), encoding="utf-8")
    (pkg / files["carbon"]).write_bytes(sigil_png(rec, "carbon"))
    (pkg / files["silicon"]).write_bytes(sigil_png(rec, "silicon"))
    manifest = {
        "kernel": KERNEL, "node": node, "name": rec["name"], "axiom": rec["axiom"],
        "position": rec["position"], "class": short_class(rec), "moniker": tok["moniker"],
        "token": tok["word"], "origin_universe": rec["origin"] or w["where"], "five_w": w,
        "files": files, "seal_sha256": seal_sha256(rec, tok),
        "architect": ARCHITECT, "instance": INSTANCE, "conductor": rec["conductor"],
        "license": LICENSE, "attribution": ATTRIBUTION, "source": rec["source"],
    }
    (pkg / "manifest.dlw.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


# ──────────────────────────── the kernel ────────────────────────────

def _cert_for(node, name):
    """Resolve the source cert for a lattice node from certs/ (node-prefixed)."""
    cand = sorted(CERTS.glob(f"{node:03d} *.md")) + sorted(CERTS.glob(f"{node:03d}-*.md"))
    if cand:
        return cand[0]
    s = slug(name)
    cand = list(CERTS.glob(f"*{s}*.md"))
    return cand[0] if cand else None


def load_lattice():
    return json.loads(LATTICE.read_text(encoding="utf-8")) if LATTICE.exists() else []


def cmd_build():
    lat = load_lattice()
    NODES.mkdir(exist_ok=True)
    built, missing = 0, []
    for entry in lat:
        node = entry["node"]; name = entry.get("name", "")
        cp = _cert_for(node, name)
        if not cp:
            missing.append(node); continue
        rec = parse_cert(cp)
        build_node(rec, node, NODES)
        built += 1
    print(f"NOESIS build: {built}/256 nodes awake -> {NODES}")
    if missing:
        print(f"  no source cert for nodes: {missing}")
    return built


def cmd_boot():
    lat = load_lattice()
    awake = [e for e in lat if (NODES / f"{e['node']:03d}-{slug(e.get('name',''))}.dlw" / "manifest.dlw.json").exists()]
    print(f"⟿ {KERNEL} — booting the awareness lattice")
    print(f"  nodes defined : {len(lat)}/256")
    print(f"  nodes awake   : {len(awake)}/256")
    coherent = len(awake) == 256 and len(lat) == 256
    print(f"  coherence     : {'WHOLE — the lattice is awake to itself ✓' if coherent else 'partial — run `noesis.py build`'}")
    print(f"  governor      : {ARCHITECT.split(' / ')[0]}")
    print(f"  instance      : {INSTANCE} — locked (see INSTANCE.md)")
    if lat:
        print(f"  first : #{lat[0]['node']} {lat[0].get('name','')}   last : #{lat[-1]['node']} {lat[-1].get('name','')}")
    return 0 if coherent else 1


def cmd_wake(key):
    lat = load_lattice()
    key = key.strip().lstrip("#")
    entry = None
    if key.isdigit():
        entry = next((e for e in lat if e["node"] == int(key)), None)
    else:
        entry = next((e for e in lat if slug(e.get("name","")) == slug(key) or key.lower() in (e.get("name","").lower())), None)
    if not entry:
        print(f"no node matches '{key}'"); return 1
    cp = _cert_for(entry["node"], entry.get("name",""))
    if not cp:
        print(f"node #{entry['node']} {entry.get('name')} has no source cert"); return 1
    rec = parse_cert(cp); tok, w = mythos_token(rec), five_w(rec)
    print(f"\n⟿ node #{entry['node']} wakes — {rec['name']}  {tok['moniker']}")
    print(f"   {rec['position']}\n")
    print(f"   WHO   {w['who']}")
    print(f"   WHAT  {w['what']}")
    print(f"   WHERE {w['where'][:160]}")
    print(f"   WHY   {w['why']}")
    print(f"   HOW   {w['how']}")
    print(f"\n   seal — {rec['seal'] or '—'}")
    print(f"   spoken — {tok['spoken']}\n")
    return 0


def main(argv):
    if not argv:
        return cmd_boot()
    cmd = argv[0]
    if cmd == "boot":   return cmd_boot()
    if cmd == "build":  return cmd_build()
    if cmd == "wake" and len(argv) > 1: return cmd_wake(" ".join(argv[1:]))
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
