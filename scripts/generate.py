"""Build the animated terminal cards for the GitHub profile README.

    python scripts/generate.py            # uses GITHUB_TOKEN to refresh data/github.json, then renders
    python scripts/generate.py --offline  # renders from the cached data/github.json

Writes assets/neofetch.svg and assets/terminal.svg. GitHub plays the CSS animations
inside these SVGs, but runs no JavaScript, so every effect here is pure CSS.
"""
import base64, datetime as dt, json, os, re, sys, urllib.request
from html import escape
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "scripts"
DATA = ROOT / "data" / "github.json"
OUT = ROOT / "assets"
USER = os.environ.get("GH_USER", "iamthoufic")

# ---------------------------------------------------------------- content
PROFILE = {
    "name": "Mohamed Thoufic",
    "now": "Final-year PG · M.Sc. Data Science",
    "seeking": "AI/ML Eng · Data Scientist · Analyst",
    "stack": "Python · SQL · R · PyTorch · Power BI",
}
ABOUT = [  # (text, colour) runs per line; "#" prefix is added automatically
    [("22", "orange", True), (" | ", "dim"), ("Physicist turned ", "muted"), ("data scientist", "fg"), (".", "muted")],
    [("Tryna be a ", "muted"), ("polymath", "fg"), (" in AI renaissance.", "muted")],
    [("I model ", "muted"), ("people", "fg"), (", not just data:", "muted")],
    [("├─ ", "line2"), ("an AI that plays like ", "muted"), ("Peter Thiel", "fg"), (";", "muted")],
    [("└─ ", "line2"), ("a CNN that predicts ", "muted"), ("my own", "fg"), (" next move.", "muted")],
    [("I get bored easily, so I ", "muted"), ("ship", "green", True), (".", "muted")],
]
SOCIALS = [  # icon, handle, url
    ("github", "iamthoufic", "https://github.com/iamthoufic"),
    ("web", "iamthoufic.com", "https://iamthoufic.com"),
    ("x", "@iamthoufic", "https://x.com/iamthoufic"),
    ("in", "mohamedthoufic", "https://www.linkedin.com/in/mohamedthoufic/"),
    ("mail", "iamthoufic@gmail.com", "mailto:iamthoufic@gmail.com"),
]
# name shown, repo (None = private, stars unknown), language, description
PROJECTS = [
    ("Minimo", None, "TypeScript", "Calm weekly planner and to-do app"),
    ("Mneme", None, "TypeScript", "Spaced-revision planner for MBBS"),
    ("Thiel Chess", "thiel-chess", "JavaScript", "AI that plays like Peter Thiel"),
    ("Quantum Chess", "quantum-chess", "Python", "5×5 quantum chess · Qiskit winner"),
    ("Mirror Mate", "mirrormate", "Jupyter Notebook", "CNN that predicts my next move"),
    ("NVIDIA × AI", "nvidia-ai-release-stock-correlation", "Python", "NVDA stock vs AI model launches"),
    ("Cube 3", "cube-3", "JavaScript", "3×3 Rubik's Cube solver in 3D"),
]
# git log --graph: graph, hash, refs [(text, colour)], type, message, detail, when
CAREER = [
    ("*   ", "a3f9c21", [("HEAD -> ", "blue"), ("main", "green"), (", ", "fg"), ("origin/open-to-work", "pink")], "merge", "seeking AI/ML · Data Science · Analyst roles", "", "2027"),
    ("|\\  ", "", [], "", "", "", ""),
    ("| * ", "7d1e0b4", [("tag: qiskit-winner", "yellow")], "award", "won IBM Qiskit Fall Fest 2026", "solo, 24 h", "Oct 2026"),
    ("| * ", "5c2a9e8", [], "work", "research generalist intern @ AEOS", "data → dashboards", "Jul–Sep 2026"),
    ("* | ", "4b8f13a", [], "edu", "M.Sc. Data Science, final year", "CGPA 8.89", "2025–27"),
    ("|/  ", "", [], "", "", "", ""),
    ("*   ", "2e7c6d1", [("tag: best-paper", "yellow")], "award", "Best Paper + 2nd rank, Sci Connect 2025", "", "2025"),
    ("*   ", "19a04fe", [], "work", "STEM educator @ Science Utsav", "", "2024–25"),
    ("*   ", "0c33b72", [("tag: v1.0", "yellow")], "init", "B.Sc. Physics", "CGPA 9.59", "2022–25"),
]
# career timeline: kind, title, note, start, end (None = a single moment), date label
TIMELINE = [
    ("edu", "B.Sc. Physics", "CGPA 9.59", 2022.55, 2025.4, "2022–25"),
    ("work", "STEM educator", "Science Utsav", 2024.45, 2025.4, "2024–25"),
    ("award", "Best Paper + 2nd rank", "Sci Connect", 2025.2, None, "2025"),
    ("edu", "M.Sc. Data Science", "CGPA 8.89", 2025.55, 2027.4, "2025–27"),
    ("work", "Research intern", "AEOS", 2026.5, 2026.75, "Jul–Sep 2026"),
    ("award", "IBM Qiskit Fall Fest", "winner", 2026.8, None, "Oct 2026"),
    ("next", "AI/ML · DS · Analyst", "open to work", 2027.0, 2028.0, "2027 →"),
]
TL_KIND = {"edu": ("edu", "teal"), "work": ("work", "blue"), "award": ("award", "yellow"), "next": ("next", "green")}
TYPE = {"merge": ("merge", "green"), "award": ("feat(award)", "yellow"), "work": ("feat(work)", "blue"),
        "edu": ("feat(edu)", "teal"), "init": ("init", "purple")}
AGENTS = [("claude", "Claude Code", "#d97757", "claude", 4127, [46.2, 58.9, 41.7]),
          ("codex", "Codex", "#e6e6e6", "openai", 5310, [27.4, 22.6, 31.8]),
          ("grok", "Grok Build", "#e6e6e6", "grok", 6022, [15.5, 22.2, 13.1])]
LANG_ICON = {"JavaScript": "javascript", "Python": "python", "Jupyter Notebook": "jupyter", "CSS": "css3", "HTML": "html5"}
LANG_NAME = {"Jupyter Notebook": "Jupyter"}
TAGLINES = ["physicist turned data scientist", "open to AI/ML Engineer · Data Scientist · Analyst roles",
            "IBM Qiskit Fall Fest 2026 winner", "iamthoufic@gmail.com"]

C = dict(bg="#0d121a", bar="#121821", line="#1d2430", line2="#262f3d", fg="#c9d1d9", dim="#6e7681",
         muted="#8b949e", green="#7ee787", teal="#ff9a4d", blue="#6cc4ff", purple="#38b2f0",
         orange="#f3cf9c", pink="#ff6b5e", yellow="#ffc94d", art="#0b0f15")
HEAT = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
HEAT_HI = ["#2a313c", "#1f7a48", "#1fa052", "#56d364", "#9cffad"]
CW = 0.5859  # Cascadia Code advance width, in em

# ---------------------------------------------------------------- data
def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token or "--offline" in sys.argv:
        return json.loads(DATA.read_text(encoding="utf-8"))
    q = """query($u:String!){user(login:$u){createdAt followers{totalCount} following{totalCount} pullRequests{totalCount}
      repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100){totalCount nodes{name stargazerCount isFork
        languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
      contributionsCollection{totalCommitContributions totalPullRequestContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql", method="POST",
                                 data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
                                 headers={"Authorization": f"bearer {token}", "User-Agent": "profile-cards"})
    data = json.load(urllib.request.urlopen(req))["data"]["user"]
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return data

def stats(d):
    days = [x for w in d["contributionsCollection"]["contributionCalendar"]["weeks"] for x in w["contributionDays"]]
    lv = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    cur = 0
    for i, x in enumerate(reversed(days)):
        if x["contributionCount"]: cur += 1
        elif i == 0: continue          # today not committed yet does not break the streak
        else: break
    best = run = 0
    for x in days:
        run = run + 1 if x["contributionCount"] else 0
        best = max(best, run)
    repos = [r for r in d["repositories"]["nodes"] if not r["isFork"]]
    sizes = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    langs = sorted(sizes.items(), key=lambda kv: -kv[1])
    top = [(n, round(s / total * 100)) for n, s in langs[:5]]
    other = 100 - sum(p for _, p in top)
    if other > 0: top.append(("Other", other))
    colors = {e["node"]["name"]: e["node"]["color"] for r in repos for e in r["languages"]["edges"]}
    return dict(days=[(x["date"], x["contributionCount"], lv[x["contributionLevel"]]) for x in days],
                total=d["contributionsCollection"]["contributionCalendar"]["totalContributions"],
                streak=cur, best=best, active=sum(1 for x in days if x["contributionCount"]),
                prs=d.get("pullRequests", {}).get("totalCount", 0),
                commits=d["contributionsCollection"].get("totalCommitContributions", 0),
                repos=len(repos), stars=sum(r["stargazerCount"] for r in repos),
                star_of={r["name"]: r["stargazerCount"] for r in repos},
                langs=[(n, p, colors.get(n) or "#6e7681") for n, p in top])

# ---------------------------------------------------------------- svg helpers
def b64(path): return base64.b64encode(Path(path).read_bytes()).decode()

def fonts():
    out = []
    for w in (400, 700):
        for sub, rng in (("latin", "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"),
                         ("symbols2", "U+2000-2001,U+2004-2008,U+200A,U+23B8-23BD,U+2500-259F")):
            out.append(f"@font-face{{font-family:'CC';font-weight:{w};unicode-range:{rng};"
                       f"src:url(data:font/woff2;base64,{b64(HERE/'fonts'/f'cascadia-{sub}-{w}.woff2')}) format('woff2')}}")
    return "".join(out)

BASE_CSS = """
text{font-family:'CC','Cascadia Code',Consolas,'SF Mono',Menlo,monospace;font-variant-ligatures:none;white-space:pre}
.f{animation:fin .4s ease both}
@keyframes fin{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.blink{animation:blink 1.1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2s ease-out infinite}
@keyframes pulse{0%{transform:scale(1);opacity:.7}70%{transform:scale(2.6);opacity:0}100%{opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation-duration:0s!important;animation-delay:0s!important}}
"""

def col(c): return C.get(c, c)

def text(x, y, runs, size=13, weight=400, cls="", style="", anchor="start", extra=""):
    spans = []
    for r in runs:
        t, c = r[0], r[1]
        b = len(r) > 2 and r[2]
        spans.append(f'<tspan fill="{col(c)}"{" font-weight=\"700\"" if b else ""}>{escape(t)}</tspan>')
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    c = f' class="{cls}"' if cls else ""
    s = f' style="{style}"' if style else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}"{a}{c}{s}{extra}>{"".join(spans)}</text>'

def delay(t): return f"animation-delay:{t:.2f}s"

class Typer:
    """A prompt line whose command types itself out, with a moving block cursor."""
    n = 0
    def __call__(self, x, y, path, cmd, start, size=13, prompt_color="teal", speed=0.065, runs=None):
        Typer.n += 1
        k = Typer.n
        cw = CW * size
        head = [("➜ ", prompt_color, True), (path + " ", "purple")]
        head_len = len(head[0][0]) + len(head[1][0])
        cx = x + (head_len + 0.7) * cw  # the arrow glyph comes from a fallback font and runs wider than one cell
        dur = len(cmd) * speed
        L = len(cmd) * cw
        css = (f"@keyframes ty{k}{{to{{transform:translateX({L:.1f}px)}}}}"
               f"@keyframes cu{k}{{0%{{opacity:1}}99%{{opacity:1}}100%{{opacity:0}}}}")
        svg = (text(x, y, head, size) + text(cx, y, runs or [(cmd, "fg")], size) +
               f'<rect x="{cx:.1f}" y="{y-size:.1f}" width="{L+cw+2:.1f}" height="{size*1.5:.1f}" fill="{C["bg"]}" '
               f'style="animation:ty{k} {dur:.2f}s steps({len(cmd)}) {start:.2f}s forwards"/>'
               f'<rect x="{cx:.1f}" y="{y-size+1:.1f}" width="{cw*.95:.1f}" height="{size*1.15:.1f}" fill="{C["green"]}" '
               f'style="animation:ty{k} {dur:.2f}s steps({len(cmd)}) {start:.2f}s forwards, cu{k} .01s linear {start+dur+.25:.2f}s forwards"/>')
        self.last = start
        return css, svg, start + dur + .3

def window(w, h, title, inner, css, extra_defs=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
<title>{escape(title)}</title>
<defs><style>{fonts()}{BASE_CSS}{css}</style>
<clipPath id="win"><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12"/></clipPath>
<linearGradient id="winbg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0f141c"/><stop offset="1" stop-color="{C['bg']}"/></linearGradient>
{extra_defs}</defs>
<g clip-path="url(#win)">
<rect width="{w}" height="{h}" fill="{C['bg']}"/>
<rect width="{w}" height="38" fill="{C['bar']}"/><rect y="38" width="{w}" height="1" fill="{C['line']}"/>
<circle cx="20" cy="19" r="6" fill="#ff5f57"/><circle cx="40" cy="19" r="6" fill="#febc2e"/><circle cx="60" cy="19" r="6" fill="#28c840"/>
{text(w/2, 23, [(title, "dim")], 12, anchor="middle")}
{inner}
</g>
<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="none" stroke="{C['line2']}"/>
</svg>'''

def icon_img(name, x, y, s, color=None):
    svg = (HERE / "icons" / f"{name}.svg").read_text(encoding="utf-8")
    if color:  # single-colour marks: paint them
        svg = re.sub(r'fill="currentColor"', f'fill="{color}"', svg)
        svg = svg.replace("<path ", f'<path fill="{color}" ', 1) if 'fill="' not in svg.split("<path", 1)[1].split(">", 1)[0] else svg
    svg = re.sub(r'\s(width|height|style)="[^"]*"', "", svg, count=3) if name in ("grok",) else svg
    return f'<image x="{x:.1f}" y="{y:.1f}" width="{s}" height="{s}" href="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"/>'

# ---------------------------------------------------------------- card 1: neofetch
def neofetch(st):
    W, PAD, FS, LH = 880, 24, 12.5, 18.75
    T = Typer()
    css = []
    c1, p1, t = T(PAD, 70, "~", "neofetch", 0.5)
    css.append(c1)

    # ---- right column (info); its height decides the square art size
    ix_off = 28
    rows = []      # (y_offset_from_top, svg_builder(x0)) — built after we know x0
    y = 14
    lines = []
    def add(builder, h=LH):
        nonlocal y
        lines.append((y, builder)); y += h
    add(lambda x, yy: text(x, yy, [("iamthoufic", "green", True), ("@", "dim"), ("github", "blue", True)], 15), 22)
    add(lambda x, yy: f'<rect x="{x}" y="{yy-9:.1f}" width="{W-PAD-x}" height="1" fill="{C["line2"]}"/>', 12)
    kv = [("Name", PROFILE["name"]), ("Now", PROFILE["now"]), ("Seeking", None), ("Stack", PROFILE["stack"])]
    for k, v in kv:
        if v is None:
            add(lambda x, yy, k=k: text(x, yy, [(k, "teal", True), (":", "dim")], FS) +
                f'<circle cx="{x+100}" cy="{yy-4:.1f}" r="3.5" fill="{C["green"]}"/><circle class="pulse" cx="{x+100}" cy="{yy-4:.1f}" r="3.5" fill="none" stroke="{C["green"]}"/>' +
                text(x + 109, yy, [(PROFILE["seeking"], "fg")], FS))
        else:
            add(lambda x, yy, k=k, v=v: text(x, yy, [(k, "teal", True), (":", "dim")], FS) + text(x + 96, yy, [(v, "fg")], FS))
    def sec(name):
        add(lambda x, yy: text(x, yy, [("# ", "dim"), (name, "purple", True)], FS) +
            f'<rect x="{x + (len(name)+3)*CW*FS:.1f}" y="{yy-4:.1f}" width="{W-PAD-x-(len(name)+3)*CW*FS:.1f}" height="1" fill="url(#fade)"/>', LH + 2)
    y += 4; sec("about")
    for runs in ABOUT:
        add(lambda x, yy, runs=runs: text(x, yy, [("# ", "dim")] + [(r[0], r[1], len(r) > 2 and r[2]) for r in runs], FS))
    y += 4; sec("stats")
    for (a, av, ac), (b, bv, bc) in ((("Repos", str(st["repos"]), "orange"), ("Stars", str(st["stars"]), "orange")),
                                       (("Contribs", str(st["total"]), "green"), ("Streak", f"{st['streak']}d", "green")),
                                       (("PRs", str(st["prs"]), "orange"), ("Commits", str(st["commits"]), "orange"))):
        add(lambda x, yy, a=a, av=av, ac=ac, b=b, bv=bv, bc=bc: text(x, yy, [(a, "teal", True), (":", "dim")], FS) +
            text(x + 96, yy, [(av, ac, True)], FS) + text(x + 190, yy, [(b, "teal", True), (":", "dim")], FS) +
            text(x + 276, yy, [(bv, bc, True)] + ([(f" / best {st['best']}d", "dim")] if b == "Streak" else []), FS))
    y += 4; sec("socials")
    pairs = [SOCIALS[0:2], SOCIALS[2:4], SOCIALS[4:5]]
    def social(x, yy, s):
        ic, handle, _ = s
        svg = (HERE / "icons" / f"social-{ic}.svg").read_text(encoding="utf-8")
        vb = re.search(r'viewBox="([^"]+)"', svg).group(1).split()
        sc = 12 / float(vb[2])
        path = "".join(re.findall(r"<path[^>]*/>", svg))
        return (f'<g transform="translate({x},{yy-10:.1f}) scale({sc:.4f})" fill="{C["teal"]}">{path}</g>' +
                text(x + 19, yy, [(handle, "blue")], FS))
    for pr in pairs:
        add(lambda x, yy, pr=pr: "".join(social(x + i * 196, yy, s) for i, s in enumerate(pr)))
    y += 2
    pal1 = ['#3b3733', '#7a4a2a', '#f47c20', '#e6c79c', '#1ea0e6', '#e2312d', '#2b8a3e', '#f4f1ea']
    pal2 = ['#5a554f', '#a8693d', '#ffa463', '#f3dcb8', '#63c3f2', '#ff6a5c', '#55b86a', '#ffffff']
    add(lambda x, yy: "".join(f'<rect x="{x+i*22}" y="{yy-12:.1f}" width="22" height="11" fill="{c}"/>' for i, c in enumerate(pal1)) +
        "".join(f'<rect x="{x+i*22}" y="{yy-1:.1f}" width="22" height="11" fill="{c}"/>' for i, c in enumerate(pal2)), 12)
    info_h = y - 4
    S = round(info_h)
    top = 92
    x0 = PAD + S + ix_off

    # ---- the NFT as true-colour ASCII inside a bevelled frame
    A = S - 12
    ROWS = 64
    lh = A / ROWS
    fs = lh * 0.98
    COLS = int(A / (CW * fs))
    im = Image.open(HERE / "pfp.jpg").convert("RGB").resize((COLS, ROWS), Image.LANCZOS)
    ramp = " .:-=+*cxoO#%@"
    q = lambda v: min(255, int(round(v / 12) * 12))
    art_rows = []
    for ry in range(ROWS):
        runs, cur, buf = [], None, ""
        for rx in range(COLS):
            r, g, b = im.getpixel((rx, ry))
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255
            ch = ramp[min(len(ramp) - 1, max(1, round(lum * (len(ramp) - 1))))]
            hexc = "#%02x%02x%02x" % (q(r), q(g), q(b))
            if hexc != cur:
                if buf: runs.append((buf, cur))
                cur, buf = hexc, ""
            buf += ch
        runs.append((buf, cur))
        spans = "".join(f'<tspan fill="{c}">{escape(t)}</tspan>' for t, c in runs)
        art_rows.append(f'<text x="{PAD+6}" y="{top+6+lh*(ry+0.82):.2f}" font-size="{fs:.2f}" font-weight="700" textLength="{A}" lengthAdjust="spacing">{spans}</text>')
    reveal_t = t + 0.1
    frame = f'''
<rect x="{PAD-2}" y="{top+6}" width="{S+4}" height="{S}" rx="18" fill="#f47c20" opacity=".22" filter="url(#glow)"/>
<rect x="{PAD}" y="{top}" width="{S}" height="{S}" rx="16" fill="url(#bevel)"/>
<rect x="{PAD+.5}" y="{top+.5}" width="{S-1}" height="{S-1}" rx="15.5" fill="none" stroke="url(#rim)"/>
<g clip-path="url(#artclip)">
  <rect x="{PAD+6}" y="{top+6}" width="{A}" height="{A}" fill="{C['art']}"/>
  {''.join(art_rows)}
  <rect x="{PAD+6}" y="{top+6}" width="{A}" height="{A}" fill="url(#vignette)"/>
  <rect x="{PAD+6-A*.6}" y="{top+6}" width="{A*.6}" height="{A}" fill="url(#sheen)" class="sheen"/>
  <rect x="{PAD+6}" y="{top+6}" width="{A}" height="{A}" fill="{C['art']}" class="cover" style="animation-delay:{reveal_t:.2f}s"/>
  <rect x="{PAD+6}" y="{top+6}" width="{A}" height="2" fill="{C['green']}" class="scan" style="animation-delay:{reveal_t:.2f}s"/>
</g>
<rect x="{PAD+6.5}" y="{top+6.5}" width="{A-1}" height="{A-1}" rx="10.5" fill="none" stroke="url(#innerbevel)" stroke-width="2"/>'''
    css.append(f"""
.cover{{transform-box:fill-box;transform-origin:bottom;animation:uncover 1.1s cubic-bezier(.6,.1,.2,1) both}}
@keyframes uncover{{from{{transform:scaleY(1)}}to{{transform:scaleY(0)}}}}
.scan{{opacity:0;animation:scan 1.1s cubic-bezier(.6,.1,.2,1) both}}
@keyframes scan{{0%{{opacity:1;transform:translateY(0)}}95%{{opacity:1}}100%{{opacity:0;transform:translateY({A}px)}}}}
.sheen{{animation:sheen 7s ease-in-out {reveal_t+1.6:.2f}s infinite}}
@keyframes sheen{{0%,70%{{transform:translateX(0)}}100%{{transform:translateX({A*1.6:.0f}px)}}}}""")
    defs = f'''
<filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="14"/></filter>
<linearGradient id="bevel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3a4252"/><stop offset=".38" stop-color="#151a22"/><stop offset=".7" stop-color="#0a0d12"/><stop offset="1" stop-color="#2a3140"/></linearGradient>
<linearGradient id="rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".35"/><stop offset=".5" stop-color="#ffffff" stop-opacity=".04"/><stop offset="1" stop-color="#000" stop-opacity=".6"/></linearGradient>
<linearGradient id="innerbevel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".28"/><stop offset=".45" stop-color="#ffffff" stop-opacity="0"/><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".6"/></linearGradient>
<radialGradient id="vignette" cx=".5" cy=".5" r=".72"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".4"/></radialGradient>
<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0"><stop offset=".3" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".16"/><stop offset=".7" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C['line2']}"/><stop offset="1" stop-color="{C['line2']}" stop-opacity="0"/></linearGradient>
<clipPath id="artclip"><rect x="{PAD+6}" y="{top+6}" width="{A}" height="{A}" rx="11"/></clipPath>'''

    info = []
    for i, (yo, b) in enumerate(lines):
        info.append(f'<g class="f" style="{delay(reveal_t + .15 + i*.05)}">{b(x0, top + yo)}</g>')
    end_y = top + S + 34
    H = end_y + 24
    last = (text(PAD, end_y, [("➜ ", "teal", True), ("~ ", "purple")], 13) +
            f'<rect class="blink" x="{PAD + 4.7*CW*13:.1f}" y="{end_y-12}" width="{CW*13*.95:.1f}" height="15" fill="{C["green"]}"/>')
    last = f'<g class="f" style="{delay(reveal_t + .4 + len(lines)*.05)}">{last}</g>'
    body = p1 + frame + "".join(info) + last
    return window(W, H, "iamthoufic@github — ~ — zsh", body, "".join(css), defs)

# ---------------------------------------------------------------- card 2: tmux
def terminal(st, style=None):
    style = style or CAREER_STYLE
    W, P = 880, 26
    T = Typer()
    css, out = [], []
    y = 38
    def divider(yy, x1=0, x2=W): out.append(f'<rect x="{x1}" y="{yy}" width="{x2-x1}" height="1" fill="{C["line"]}"/>')

    # ---- pane: ls
    y += 30
    c, s, t = T(P, y, "~/projects", "ls -l", 0.4); css.append(c); out.append(s)
    t0 = t
    perm = [("d", "blue"), ("r", "yellow"), ("w", "pink"), ("x", "green"), ("r", "yellow"), ("-", "dim"), ("x", "green"), ("r", "yellow"), ("-", "dim"), ("x", "green")]
    for i, (name, repo, lang, desc) in enumerate(PROJECTS):
        yy = y + 30 + i * 24
        stars = st["star_of"].get(repo, 0) if repo else 0
        lc = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#3572A5", "Jupyter Notebook": "#DA5B0B"}.get(lang, "#6e7681")
        row = (text(P + 4, yy, perm, 12.5) +
               f'<rect x="{P+104}" y="{yy-9}" width="8" height="8" rx="2" fill="{lc}"/>' +
               text(P + 122, yy, [(name, "blue", True)], 12.5) +
               text(P + 270, yy, [("# ", "dim"), (desc, "muted")], 12.5) +
               text(W - P - 4, yy, [("★ " + str(stars), "yellow")] if stars else [("☆ 0", "dim")], 12.5, anchor="end"))
        if i < len(PROJECTS) - 1:
            row += f'<rect x="{P}" y="{yy+8}" width="{W-2*P}" height="1" fill="{C["line"]}" opacity=".7"/>'
        out.append(f'<g class="f" style="{delay(t0 + i*.09)}">{row}</g>')
    y = y + 30 + len(PROJECTS) * 24
    out.append(f'<g class="f" style="{delay(t0 + .7)}">{text(P, y, [("total 7 · pinned projects", "dim")], 12)}</g>')
    y += 22; divider(y)

    # ---- pane: career (three looks; CAREER_STYLE picks one)
    if style == "tree":
        y = career_tree(y, t0, T, css, out, W, P)
        t = T.last
    elif style == "session":
        y = career_session(y, t0, T, css, out, W, P)
        t = T.last
    elif style == "metro":
        y = career_metro(y, t0, T, css, out, W, P)
        t = T.last
    else:
        # ---- pane: career, drawn as a timeline (Gantt bars across the years)
        y += 30
        c, s, t = T(P, y, "~", "career --timeline --since 2022", t0 + .9); css.append(c); out.append(s)
        lx, ax0, ax1 = P, P + 262, W - P - 92          # label column, then the time axis
        y0, y1 = 2022.0, 2028.0
        X = lambda v: ax0 + (ax1 - ax0) * (v - y0) / (y1 - y0)
        today = dt.date.today()
        now = today.year + (today.timetuple().tm_yday - 1) / 365
        top = y + 30
        rows_h = 26
        bottom = top + 14 + len(TIMELINE) * rows_h
        # year ruler
        ruler = ""
        for yr in range(int(y0), int(y1) + 1):
            xx = X(yr)
            ruler += f'<rect x="{xx:.1f}" y="{top+6}" width="1" height="{bottom-top-6}" fill="{C["line"]}" opacity=".8"/>'
            if yr < y1:
                ruler += text(xx + 4, top, [(str(yr), "dim")], 10.5)
        out.append(f'<g class="f" style="{delay(t + .05)}">{ruler}</g>')
        for i, (kind, title, note, start, end, when) in enumerate(TIMELINE):
            yy = top + 14 + i * rows_h + 16
            tag, tc = TL_KIND[kind]
            row = text(lx, yy, [(tag.ljust(6), tc, True), (title, "fg")] + ([(" · " + note, "dim")] if note else []), 12)
            col_ = col(tc)
            d_ = t + .35 + i * .12
            if end is None:                                       # a single moment: an award
                cx_ = X(start)
                row += (f'<g class="pop" style="animation-delay:{d_+.3:.2f}s;transform-origin:{cx_:.1f}px {yy-4:.1f}px">'
                        f'<rect x="{cx_-5:.1f}" y="{yy-9:.1f}" width="10" height="10" fill="{col_}" transform="rotate(45 {cx_:.1f} {yy-4:.1f})"/>'
                        f'<circle class="ring" cx="{cx_:.1f}" cy="{yy-4:.1f}" r="7" fill="none" stroke="{col_}" style="animation-delay:{d_+1.2:.2f}s"/></g>')
            else:
                x1_, x2_ = X(start), X(min(end, y1))
                done = min(max(now, start), end)                  # the part already lived
                xd = X(done)
                row += (f'<mask id="tl{i}"><rect x="{x1_:.1f}" y="{yy-10}" width="{x2_-x1_:.1f}" height="11" fill="url(#seg)"/></mask>'
                        f'<g mask="url(#tl{i})">'
                        f'<rect x="{x1_:.1f}" y="{yy-10}" width="{max(xd-x1_,0):.1f}" height="11" fill="{col_}" class="grow" style="animation-delay:{d_:.2f}s"/>'
                        f'<rect x="{xd:.1f}" y="{yy-10}" width="{max(x2_-xd,0):.1f}" height="11" fill="{col_}" opacity=".28" class="grow" style="animation-delay:{d_+.5:.2f}s"/>'
                        f'<rect x="{x1_:.1f}" y="{yy-10}" width="70" height="11" fill="url(#wave)" class="wave" style="animation-delay:{t + 2 + i*.25:.2f}s"/></g>')
                if end >= y1:                                     # open-ended: an arrow off the edge
                    row += text(x2_ + 3, yy, [("▸", tc, True)], 12, cls="blink")
            row += text(W - P, yy, [(when, "dim")], 11.5, anchor="end")
            out.append(f'<g class="f" style="{delay(t + .15 + i*.1)}">{row}</g>')
        # the "now" cursor
        xn = X(now)
        out.append(f'<g class="f" style="{delay(t + 1.4)}">'
                   f'<rect x="{xn-.75:.1f}" y="{top+4}" width="1.5" height="{bottom-top}" fill="{C["green"]}" class="nowline"/>'
                   f'<rect x="{xn-16:.1f}" y="{bottom+2}" width="32" height="15" rx="3" fill="{C["green"]}"/>'
                   f'{text(xn, bottom+13, [("now", "#08130b", True)], 10.5, anchor="middle")}</g>')
        css.append(".pop{transform-box:view-box;animation:pop2 .5s cubic-bezier(.3,1.6,.5,1) both}"
                   "@keyframes pop2{from{opacity:0;transform:scale(0)}to{opacity:1;transform:scale(1)}}"
                   ".ring{transform-box:fill-box;transform-origin:center;opacity:0;animation:ring 3s ease-out infinite}"
                   "@keyframes ring{0%{opacity:.8;transform:scale(.6)}60%,100%{opacity:0;transform:scale(2)}}"
                   ".nowline{animation:nowp 2.4s ease-in-out infinite}@keyframes nowp{50%{opacity:.35}}")
        y = bottom + 13
        legend = (text(P, y, [("━ ", "fg"), ("done   ", "dim"), ("━ ", "#4a5160"), ("ahead   ", "dim"), ("◆ ", "yellow"), ("award", "dim")], 10.5))
        out.append(f'<g class="f" style="{delay(t + 1.5)}">{legend}</g>')
    t_career = t
    y += 16; divider(y)

    # ---- split: languages | agents
    split_top = y
    y += 30
    mid = W // 2
    c, s, t = T(P, y, "~", "cat languages.txt", t_career + 1.2); css.append(c); out.append(s)
    c2, s2, t2 = T(mid + 22, y, "~", "ps -o pid,%cpu,cmd -C claude,codex,grok", t_career + 1.4, size=12); css.append(c2); out.append(s2)
    # segmented bar mask
    out.append(f'<pattern id="seg" width="8" height="12" patternUnits="userSpaceOnUse"><rect width="6" height="12" fill="#fff"/></pattern>'
               f'<pattern id="seg2" width="6" height="12" patternUnits="userSpaceOnUse"><rect width="4" height="12" fill="#fff"/></pattern>')
    bx, bw = P + 118, mid - P - 118 - 56
    top_pct = st["langs"][0][1] or 1
    for i, (n, p, c_) in enumerate(st["langs"]):
        yy = y + 30 + i * 25
        ic = LANG_ICON.get(n)
        icon = icon_img(ic, P, yy - 12, 15) if ic else text(P + 1, yy, [("{}", "dim")], 11)
        w = bw * p / top_pct
        out.append(f'<mask id="m{i}"><rect x="{bx}" y="{yy-10}" width="{bw}" height="11" fill="url(#seg)"/></mask>')
        row = (icon + text(P + 22, yy, [(LANG_NAME.get(n, n), "fg")], 12.5) +
               f'<g mask="url(#m{i})"><rect x="{bx}" y="{yy-10}" width="{bw}" height="11" fill="{C["fg"]}" opacity=".08"/>'
               f'<rect x="{bx}" y="{yy-10}" width="{w:.1f}" height="11" fill="{c_}" class="grow" style="animation-delay:{t + .3 + i*.07:.2f}s"/>'
               f'<rect x="{bx}" y="{yy-10}" width="{bw*.35:.1f}" height="11" fill="url(#wave)" class="wave" style="animation-delay:{t + 1.6 + i*.14:.2f}s"/></g>' +
               text(mid - 22, yy, [(f"{p}%", "muted")], 12.5, anchor="end"))
        out.append(f'<g class="f" style="{delay(t + .1 + i*.07)}">{row}</g>')
    sy = y + 30 + len(st["langs"]) * 25 - 4
    x = P; parts = []
    for n, p, c_ in st["langs"]:
        ww = (mid - 2 * P) * p / 100
        parts.append(f'<rect x="{x:.1f}" y="{sy}" width="{max(ww-2,1):.1f}" height="6" fill="{c_}"/>'); x += ww
    out.append(f'<clipPath id="stk"><rect x="{P}" y="{sy}" width="{mid-2*P}" height="6" rx="3" class="grow" style="animation-delay:{t+.6:.2f}s"/></clipPath>'
               f'<g clip-path="url(#stk)">{"".join(parts)}<rect x="{P}" y="{sy}" width="{(mid-2*P)*.3:.1f}" height="6" fill="url(#wave)" class="wave" style="animation-delay:{t+2.5:.2f}s"/></g>')
    # agents
    ax = mid + 22
    out.append(f'<g class="f" style="{delay(t2 + .1)}">{text(ax, y + 28, [("PID", "dim")], 11)}{text(ax + 52, y + 28, [("CMD", "dim")], 11)}{text(W - P - 150, y + 28, [("%CPU", "dim")], 11)}</g>')
    cpu_x, cpu_w = W - P - 150, 100
    for i, (binary, prod, c_, ic, pid, cpus) in enumerate(AGENTS):
        yy = y + 58 + i * 30
        mono = icon_img(ic, ax + 52, yy - 12, 14, color=c_)
        row = (text(ax, yy, [(str(pid), "dim")], 12) + mono + text(ax + 72, yy, [(binary, "fg", True), ("  " + prod, "dim")], 12) +
               f'<circle cx="{ax + 72 + (len(binary)+2+len(prod))*CW*12 + 10:.1f}" cy="{yy-4}" r="3" fill="{C["green"]}"/>'
               f'<mask id="cm{i}"><rect x="{cpu_x}" y="{yy-9}" width="{cpu_w}" height="9" fill="url(#seg2)"/></mask>'
               f'<g mask="url(#cm{i})"><rect x="{cpu_x}" y="{yy-9}" width="{cpu_w}" height="9" fill="{C["fg"]}" opacity=".08"/>'
               f'<rect x="{cpu_x}" y="{yy-9}" width="{cpu_w}" height="9" fill="{c_}" class="cpu{i}"/>'
               f'<rect x="{cpu_x}" y="{yy-9}" width="36" height="9" fill="url(#wave)" class="wave2" style="animation-delay:{t2 + 1.2 + i*.35:.2f}s"/></g>')
        for k, v in enumerate(cpus):
            row += text(W - P, yy, [(f"{v:.1f}", "muted")], 12, anchor="end", cls=f"pc pc{k}")
        frac = [v / 100 for v in cpus]
        css.append(f"@keyframes cpu{i}{{0%,30%{{transform:scaleX({frac[0]})}}33%,63%{{transform:scaleX({frac[1]})}}66%,96%{{transform:scaleX({frac[2]})}}100%{{transform:scaleX({frac[0]})}}}}"
                   f".cpu{i}{{transform-box:fill-box;transform-origin:left;transform:scaleX({frac[0]});animation:cpu{i} {4.2+i*.4:.1f}s ease-in-out {t2+.5:.2f}s infinite}}")
        out.append(f'<g class="f" style="{delay(t2 + .2 + i*.1)}">{row}</g>')
    css.append(".pc{opacity:0;animation:pcs 4.2s steps(1) infinite}.pc0{animation-delay:0s}.pc1{animation-delay:-2.8s}.pc2{animation-delay:-1.4s}"
               "@keyframes pcs{0%{opacity:1}33.33%{opacity:0}100%{opacity:0}}")
    out.append(f'<g class="f" style="{delay(t2 + .6)}">{text(ax, y + 58 + 3*30 + 2, [("3 agents running · my AI pair-programmers", "dim")], 11.5)}</g>')
    y = max(sy + 28, y + 58 + 3 * 30 + 24)
    out.append(f'<rect x="{mid}" y="{split_top}" width="1" height="{y-split_top}" fill="{C["line"]}"/>')
    divider(y)

    # ---- pane: contributions (real data)
    y += 30
    c, s, t = T(P, y, "~", f"gh contributions --user {USER}", t_career + 2.6); css.append(c); out.append(s)
    days = st["days"]
    first = dt.date.fromisoformat(days[0][0])
    lead = (first.weekday() + 1) % 7      # GitHub weeks start on Sunday
    cols = (len(days) + lead + 6) // 7
    gx, gw = P, W - 2 * P
    pitch = gw / cols
    cell = pitch - 3
    gy = y + 34
    months, cells = [], []
    for i, (d, n, lvl) in enumerate(days):
        k = i + lead
        cx, cy = k // 7, k % 7
        day = dt.date.fromisoformat(d)
        if day.day <= 7 and cy == 0 or i == 0:
            months.append((cx, day.strftime("%b")))
        wave_d = t + 2.4 + (cx + cy * .7) * .055
        cells.append(f'<rect x="{gx + cx*pitch:.2f}" y="{gy + cy*pitch:.2f}" width="{cell:.2f}" height="{cell:.2f}" rx="2" class="h{lvl}" '
                     f'style="animation-delay:{t + .2 + cx*.014 + cy*.006:.3f}s,{wave_d:.3f}s"><title>{n or "No"} contribution{"" if n == 1 else "s"} on {day.strftime("%B %-d") if os.name != "nt" else day.strftime("%B %d").replace(" 0", " ")}</title></rect>')
    keep = [m for j, m in enumerate(months) if j == 0 or m[0] - months[j-1][0] > 2]
    out.append("".join(f'<g class="f" style="{delay(t + .1)}">{text(gx + cx*pitch, gy - 8, [(lab, "dim")], 10.5)}</g>' for cx, lab in keep))
    out.append("".join(cells))
    for lv in range(5):
        css.append(f".h{lv}{{fill:{HEAT[lv]};animation:pop .35s ease both,hw{lv} 5.5s ease-in-out infinite}}"
                   f"@keyframes hw{lv}{{0%,14%,100%{{fill:{HEAT[lv]}}}5%{{fill:{HEAT_HI[lv]}}}}}")
    css.append("@keyframes pop{from{opacity:0}to{opacity:1}}")
    y = gy + 7 * pitch + 14
    lg = text(P, y + 10, [("less", "dim")], 10.5) + "".join(f'<rect x="{P + 32 + i*14}" y="{y+1}" width="10" height="10" rx="2" fill="{HEAT[i]}"/>' for i in range(5)) + text(P + 32 + 5*14 + 4, y + 10, [("more", "dim")], 10.5)
    out.append(f'<g class="f" style="{delay(t + 1)}">{lg}</g>')
    cards = [("CURRENT STREAK", str(st["streak"]), "days"), ("LONGEST STREAK", str(st["best"]), "days"), ("LAST 12 MONTHS", str(st["total"]), "contributions")]
    cw_, cx0 = 170, W - P - 3 * 170 - 2 * 10
    for i, (lab, v, unit) in enumerate(cards):
        x = cx0 + i * (cw_ + 10)
        out.append(f'<g class="f" style="{delay(t + 1.1 + i*.1)}"><rect x="{x}" y="{y-6}" width="{cw_}" height="44" rx="8" fill="#ffffff" fill-opacity=".015" stroke="{C["line"]}"/>'
                   f'{text(x+10, y+8, [(lab, "dim")], 9.5)}{text(x+10, y+29, [(v, "fg", True), ("  " + unit, "muted")], 15)}</g>')
    y += 54

    # ---- status bar
    sb = y
    H = sb + 26
    tag_x = 70 + 80
    status = (f'<rect x="0" y="{sb}" width="{W}" height="26" fill="#0a0d12"/><rect x="0" y="{sb}" width="{W}" height="1" fill="{C["line"]}"/>'
              f'<rect x="0" y="{sb}" width="66" height="26" fill="{C["green"]}"/>{text(10, sb+17, [("❐ dev", "#08130b", True)], 11.5)}'
              f'{text(78, sb+17, [("~/thoufic", "green", True)], 11.5)}')
    for i, tg in enumerate(TAGLINES):
        status += text(tag_x, sb + 17, [(tg, "muted")], 11.5, cls=f"tg tg{i}")
    css.append(f".tg{{opacity:0;animation:tgs {len(TAGLINES)*3.5}s infinite}}" +
               "".join(f".tg{i}{{animation-delay:{i*3.5 - .01:.2f}s}}" for i in range(len(TAGLINES))) +
               f"@keyframes tgs{{0%{{opacity:0}}2%{{opacity:1}}{100/len(TAGLINES)-2:.1f}%{{opacity:1}}{100/len(TAGLINES):.1f}%{{opacity:0}}100%{{opacity:0}}}}")
    rx = W
    for label, bg, fg in (("iamthoufic", C["blue"], "#06121f"), ("India", C["line2"], C["fg"])):
        w = len(label) * CW * 11.5 + 20
        rx -= w
        status += f'<rect x="{rx:.1f}" y="{sb}" width="{w:.1f}" height="26" fill="{bg}"/>' + text(rx + 10, sb + 17, [(label, fg, True)], 11.5)
    out.append(status)

    defs = (f'<linearGradient id="wave" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    css.append(""".grow{transform-box:fill-box;transform-origin:left;animation:grow 1.1s cubic-bezier(.2,.8,.2,1) both}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.wave{animation:wave 5.5s cubic-bezier(.45,0,.55,1) infinite both;transform:translateX(-130px)}
@keyframes wave{0%{transform:translateX(-130px)}60%,100%{transform:translateX(400px)}}
.wave2{animation:wave2 4.5s cubic-bezier(.45,0,.55,1) infinite both;transform:translateX(-40px)}
@keyframes wave2{0%{transform:translateX(-40px)}55%,100%{transform:translateX(110px)}}""")
    return window(W, H, "tmux — dev — 5 panes", "".join(out), "".join(css), defs)


# ---------------------------------------------------------------- career: alternative looks
CAREER_STYLE = os.environ.get("CAREER_STYLE", "session")   # session | timeline | tree | metro
TREE = [  # year folder, then (kind, title, note, when) files inside it, newest first
    ("2027", [("next", "AI/ML Engineer · Data Scientist · Analyst", "open to work", "")]),
    ("2026", [("award", "IBM Qiskit Fall Fest", "winner, solo in 24 h", "Oct"),
              ("work", "Research generalist intern @ AEOS", "data → dashboards", "Jul–Sep")]),
    ("2025", [("edu", "M.Sc. Data Science", "CGPA 8.89", "2025–27"),
              ("award", "Best Paper + 2nd rank", "Sci Connect 2025", "")]),
    ("2024", [("work", "STEM educator @ Science Utsav", "", "2024–25")]),
    ("2022", [("edu", "B.Sc. Physics", "CGPA 9.59", "2022–25")]),
]


# career as shell history: (when, command, output kind, output text). Kinds: ok, star, progress, wait
SESSION = [
    ("2022–25", 'enroll --degree "B.Sc. Physics"', "ok", "graduated · CGPA 9.59"),
    ("2024–25", 'teach --role "STEM educator" --at "Science Utsav"', "ok", "done"),
    ("2025", 'submit thesis.pdf --to "Sci Connect 2025"', "star", "Best Paper + 2nd rank"),
    ("2025–27", 'enroll --degree "M.Sc. Data Science"', "progress", "CGPA 8.89"),
    ("Jul–Sep 2026", 'intern --at AEOS --role "research generalist"', "ok", "scraped data → datasets → dashboards"),
    ("Oct 2026", 'qiskit-fallfest --solo --hours 24 --build quantum-chess', "star", "winner · IBM Qiskit Fall Fest 2026"),
    ("2027", 'hire --role "AI/ML Engineer | Data Scientist | Analyst"', "wait", "awaiting offers · iamthoufic@gmail.com"),
]


def shell_runs(cmd):
    """Light syntax colouring for a command line: program, flags, quoted strings."""
    runs = []
    for i, tok in enumerate(re.findall(r'"[^"]*"|\s+|[^\s"]+', cmd)):
        if tok.isspace(): runs.append((tok, "fg"))
        elif i == 0: runs.append((tok, "green", True))
        elif tok.startswith("--"): runs.append((tok, "purple"))
        elif tok.startswith('"'): runs.append((tok, "orange"))
        else: runs.append((tok, "fg"))
    return runs


def career_session(y, t0, T, css, out, W, P):
    """Each milestone is a command typed at the prompt, with its output underneath."""
    start = t0 + .9
    first = start
    y += 28
    # section title: a typed command, like the other panes ("git log --graph --oneline career" before)
    c, s_, t_ = T(P, y, "~", "history --replay career", start)
    css.append(c); out.append(s_)
    start = t_ + .2
    y += 28
    today = dt.date.today()
    for i, (when, cmd, kind, msg) in enumerate(SESSION):
        c, s, t_end = T(P, y, "~", cmd, start, size=12.5, speed=0.028, runs=shell_runs(cmd))
        css.append(c); out.append(s)
        out.append(f'<g class="f" style="{delay(start)}">{text(W - P, y, [("[", "line2"), (when, "dim"), ("]", "line2")], 11, anchor="end")}</g>')
        oy = y + 18
        if kind == "ok":
            o = text(P + 16, oy, [("✓ ", "green", True), (msg, "muted")], 12)
        elif kind == "star":
            o = text(P + 16, oy, [("★ ", "yellow", True), (msg, "yellow", True)], 12)
        elif kind == "progress":
            frac = min(1, max(0, (today.year + today.timetuple().tm_yday / 365 - 2025.55) / (2027.4 - 2025.55)))
            bx_ = P + 16 + 15 * CW * 12
            o = (text(P + 16, oy, [("▸ ", "teal", True), ("in progress", "muted")], 12) +
                 f'<mask id="msc"><rect x="{bx_:.1f}" y="{oy-10}" width="144" height="11" fill="url(#seg)"/></mask>'
                 f'<g mask="url(#msc)"><rect x="{bx_:.1f}" y="{oy-10}" width="144" height="11" fill="{C["fg"]}" opacity=".08"/>'
                 f'<rect x="{bx_:.1f}" y="{oy-10}" width="{144*frac:.1f}" height="11" fill="{C["teal"]}" class="grow" style="animation-delay:{t_end:.2f}s"/>'
                 f'<rect x="{bx_:.1f}" y="{oy-10}" width="50" height="11" fill="url(#wave)" class="wave" style="animation-delay:{t_end+1.2:.2f}s"/></g>' +
                 text(bx_ + 152, oy, [(f"{round(frac*100)}%", "fg", True), ("  · " + msg, "muted")], 12))
        else:  # wait: the open question, with a live dot and a blinking cursor
            o = (f'<circle cx="{P+20}" cy="{oy-4}" r="3.5" fill="{C["green"]}"/>'
                 f'<circle class="pulse" cx="{P+20}" cy="{oy-4}" r="3.5" fill="none" stroke="{C["green"]}"/>' +
                 text(P + 30, oy, [(msg.split(" · ")[0], "green", True), (" · ", "dim"), (msg.split(" · ")[1], "blue")], 12))
        out.append(f'<g class="f" style="{delay(t_end)}">{o}</g>')
        start = t_end + .35
        y += 44
    # a fresh prompt with a blinking cursor at the end of the session
    out.append(f'<g class="f" style="{delay(start)}">{text(P, y, [("➜ ", "teal", True), ("~ ", "purple")], 12.5)}'
               f'<rect class="blink" x="{P + 4.7*CW*12.5:.1f}" y="{y-11}" width="{CW*12.5*.95:.1f}" height="14" fill="{C["green"]}"/></g>')
    T.last = first          # later panes start alongside this one, not after the whole session
    return y + 10


def career_tree(y, t0, T, css, out, W, P):
    y += 30
    c, s, t = T(P, y, "~", "tree --dirsfirst ~/career", t0 + .9); css.append(c); out.append(s)
    lines = [[("~/career", "blue", True)]]
    meta = [None]
    for i, (yr, files) in enumerate(TREE):
        last_dir = i == len(TREE) - 1
        lines.append([("└── " if last_dir else "├── ", "line2"), (yr + "/", "blue", True)])
        meta.append(None)
        for j, (kind, title, note, when) in enumerate(files):
            stem = "    " if last_dir else "│   "
            br = "└── " if j == len(files) - 1 else "├── "
            tag, tc = TL_KIND[kind]
            runs = [(stem, "line2"), (br, "line2"), (tag.ljust(6), tc, True), (title, "fg")]
            if note: runs.append(("  # " + note, "dim"))
            lines.append(runs)
            meta.append((kind, when))
    for i, runs in enumerate(lines):
        yy = y + 28 + i * 20
        row = text(P, yy, runs, 12.5)
        m = meta[i]
        if m:
            kind, when = m
            if when: row += text(W - P, yy, [(when, "dim")], 11.5, anchor="end")
            if kind == "next":
                row += (f'<circle cx="{W-P-6}" cy="{yy-4}" r="3.5" fill="{C["green"]}"/>'
                        f'<circle class="pulse" cx="{W-P-6}" cy="{yy-4}" r="3.5" fill="none" stroke="{C["green"]}"/>')
            if kind == "edu" and when == "2025–27":            # in progress: a small progress bar
                today = dt.date.today()
                frac = min(1, max(0, (today.year + today.timetuple().tm_yday / 365 - 2025.55) / (2027.4 - 2025.55)))
                bx_ = W - P - 150
                row += (f'<rect x="{bx_}" y="{yy-8}" width="80" height="6" rx="3" fill="{C["line2"]}"/>'
                        f'<rect x="{bx_}" y="{yy-8}" width="{80*frac:.1f}" height="6" rx="3" fill="{C["teal"]}" class="grow" style="animation-delay:{t+.6+i*.07:.2f}s"/>'
                        + text(bx_ - 6, yy, [(f"{round(frac*100)}%", "muted")], 10.5, anchor="end"))
        out.append(f'<g class="f" style="{delay(t + .1 + i*.07)}">{row}</g>')
    y = y + 28 + len(lines) * 20
    files = sum(len(f) for _, f in TREE)
    out.append(f'<g class="f" style="{delay(t + .2 + len(lines)*.07)}">{text(P, y, [(f"{len(TREE)} directories, {files} files", "dim")], 12)}</g>')
    return y


def career_metro(y, t0, T, css, out, W, P):
    y += 30
    c, s, t = T(P, y, "~", "career --map", t0 + .9); css.append(c); out.append(s)
    stops = TIMELINE
    n = len(stops)
    x0, x1 = P + 60, W - P - 60
    gap = (x1 - x0) / (n - 1)
    X = lambda i: x0 + i * gap
    ly = y + 108                                  # the line
    today = dt.date.today()
    now = today.year + (today.timetuple().tm_yday - 1) / 365
    # where "now" sits between two stops (stops are evenly spaced, not to scale)
    k = max(i for i, st_ in enumerate(stops) if st_[3] <= now)
    nxt = stops[k + 1][3] if k + 1 < n else now + 1
    xn = X(k) + gap * min(1, (now - stops[k][3]) / max(nxt - stops[k][3], .01))
    dl = t + .3
    line = (f'<rect x="{x0}" y="{ly-2}" width="{xn-x0:.1f}" height="4" rx="2" fill="url(#metro)" class="grow" style="animation-delay:{dl:.2f}s"/>'
            f'<line x1="{xn:.1f}" y1="{ly}" x2="{x1+30}" y2="{ly}" stroke="{C["line2"]}" stroke-width="3" stroke-dasharray="6 5" class="f" style="{delay(dl+1)}"/>'
            + text(x1 + 34, ly + 4, [("▸", "green", True)], 13, cls="blink"))
    out.append(line)
    for i, (kind, title, note, start, end, when) in enumerate(stops):
        tag, tc = TL_KIND[kind]
        cx_ = X(i); up = i % 2 == 0
        future = start > now
        d_ = dl + .15 + i * .14
        if kind == "award":
            mark = f'<rect x="{cx_-6:.1f}" y="{ly-6}" width="12" height="12" fill="{col(tc)}" stroke="{C["bg"]}" stroke-width="2.5" transform="rotate(45 {cx_:.1f} {ly})"/>'
        elif future:
            mark = f'<circle cx="{cx_:.1f}" cy="{ly}" r="7" fill="{C["bg"]}" stroke="{col(tc)}" stroke-width="2.5"/>'
        else:
            mark = f'<circle cx="{cx_:.1f}" cy="{ly}" r="8" fill="{C["bg"]}" stroke="{col(tc)}" stroke-width="3"/><circle cx="{cx_:.1f}" cy="{ly}" r="3" fill="{col(tc)}"/>'
        if up:
            tick = f'<rect x="{cx_-.5:.1f}" y="{ly-30}" width="1" height="20" fill="{C["line2"]}"/>'
            lab = (text(cx_, ly - 66, [(when, "dim")], 10.5, anchor="middle") +
                   text(cx_, ly - 51, [(title, tc, True)], 11.5, anchor="middle") +
                   text(cx_, ly - 37, [(note, "muted")], 10.5, anchor="middle"))
        else:
            tick = f'<rect x="{cx_-.5:.1f}" y="{ly+10}" width="1" height="20" fill="{C["line2"]}"/>'
            lab = (text(cx_, ly + 45, [(title, tc, True)], 11.5, anchor="middle") +
                   text(cx_, ly + 59, [(note, "muted")], 10.5, anchor="middle") +
                   text(cx_, ly + 73, [(when, "dim")], 10.5, anchor="middle"))
        out.append(f'<g class="pop" style="animation-delay:{d_:.2f}s;transform-origin:{cx_:.1f}px {ly}px">{mark}</g>'
                   f'<g class="f" style="{delay(d_ + .15)}">{tick}{lab}</g>')
    # the train: a glowing dot that rides the line up to today, then waits there pulsing
    css.append(f".train{{animation:ride 4.5s cubic-bezier(.5,0,.3,1) {dl+1.4:.2f}s infinite both}}"
               f"@keyframes ride{{0%{{transform:translateX(0);opacity:0}}5%{{opacity:1}}70%,92%{{transform:translateX({xn-x0:.1f}px);opacity:1}}100%{{transform:translateX({xn-x0:.1f}px);opacity:0}}}}")
    out.append(f'<g class="train"><circle cx="{x0}" cy="{ly}" r="9" fill="{C["green"]}" opacity=".25"/><circle cx="{x0}" cy="{ly}" r="4.5" fill="{C["green"]}"/></g>')
    out.append(f'<g class="f" style="{delay(dl+1.2)}"><rect x="{xn-16:.1f}" y="{ly+12}" width="32" height="15" rx="3" fill="{C["green"]}"/>'
               f'{text(xn, ly+23, [("now", "#08130b", True)], 10.5, anchor="middle")}</g>')
    out.append(f'<linearGradient id="metro" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C["purple"]}"/>'
               f'<stop offset=".5" stop-color="{C["teal"]}"/><stop offset="1" stop-color="{C["yellow"]}"/></linearGradient>')
    if ".pop{" not in "".join(css):
        css.append(".pop{transform-box:view-box;animation:pop2 .5s cubic-bezier(.3,1.6,.5,1) both}"
                   "@keyframes pop2{from{opacity:0;transform:scale(0)}to{opacity:1;transform:scale(1)}}")
    return ly + 76

# ---------------------------------------------------------------- main
def main():
    st = stats(fetch())
    OUT.mkdir(exist_ok=True)
    (OUT / "neofetch.svg").write_text(neofetch(st), encoding="utf-8")
    (OUT / "terminal.svg").write_text(terminal(st), encoding="utf-8")
    if "--preview" in sys.argv:          # every career look side by side, for choosing (not published)
        pv = ROOT / "preview"; pv.mkdir(exist_ok=True)
        for style in ("session", "timeline", "tree", "metro"):
            (pv / f"terminal-{style}.svg").write_text(terminal(st, style), encoding="utf-8")
    summary = {k: st[k] for k in ("total", "streak", "best", "active", "prs", "commits", "repos", "stars")}
    summary["langs"] = [[n, pc] for n, pc, _ in st["langs"]]
    summary["days"] = len(st["days"])
    summary["last_day"] = st["days"][-1][0]
    (ROOT / "data" / "stats.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(f"contributions={st['total']} streak={st['streak']} best={st['best']} repos={st['repos']} stars={st['stars']}")
    print("langs", st["langs"])

if __name__ == "__main__":
    main()
