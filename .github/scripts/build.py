#!/usr/bin/env python3
"""Draw the profile dashboard from live GitHub data.

Writes light and dark SVGs to assets/: hero, stats, contributions, stack,
projects header and one card per project in .github/profile.json.
Standard library only. Text is drawn from glyphs.json (Inter), so the
images need no web font.

  python3 .github/scripts/build.py                     # fetch from GitHub
  python3 .github/scripts/build.py --save data.json    # fetch and keep a copy
  python3 .github/scripts/build.py --snapshot data.json
"""
import base64
import datetime as dt
import json
import math
import os
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "assets"
CONFIG = json.loads((ROOT / ".github" / "profile.json").read_text(encoding="utf-8"))
FONT = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))
UPEM = FONT["upem"]
TOKEN = os.environ.get("GITHUB_TOKEN", "")
USER = os.environ.get("PROFILE_USER") or CONFIG["user"]

W = 960
CARD_R = 14

LINGUIST = {
    "Python": "#3572A5", "JavaScript": "#F1E05A", "TypeScript": "#3178C6", "HTML": "#E34C26",
    "Java": "#B07219", "C++": "#F34B7D", "CSS": "#663399", "Jupyter Notebook": "#DA5B0B",
    "SCSS": "#C6538C", "Kotlin": "#A97BFF", "TSQL": "#E38C00", "PLSQL": "#DAD8D8",
    "Scala": "#C22D40", "PowerShell": "#012456", "Makefile": "#427819", "Shell": "#89E051",
    "Cypher": "#34C0EB", "Batchfile": "#C1F12E", "CMake": "#DA3434", "Dockerfile": "#384D54",
    "C": "#555555", "Go": "#00ADD8", "Rust": "#DEA584", "C#": "#178600",
}

THEMES = {
    "dark": dict(card="#0D1117", border="#3D444D", title="#F0F6FC", sub="#9198A1",
                 faint="#656C76", link="#4493F8", live="#3FB950", other="#3D444D",
                 heat=["#151B23", "#0E4429", "#006D32", "#26A641", "#39D353"]),
    "light": dict(card="#FFFFFF", border="#D1D9E0", title="#1F2328", sub="#59636E",
                  faint="#818B98", link="#0969DA", live="#1A7F37", other="#D1D9E0",
                  heat=["#EFF2F5", "#ACEEBB", "#4AC26B", "#2DA44E", "#116329"]),
}

ICONS = {
    "folder": "M3 7.5A2.5 2.5 0 0 1 5.5 5H9l2 2.2h7.5A2.5 2.5 0 0 1 21 9.7v7.8a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5z",
    "pulse": "M3 12h4l2.5-6.5 5 13L17 12h4",
    "flame": "M12 21.5c3.9 0 6.5-2.7 6.5-6.3 0-3.4-2.2-5.1-3.6-7.8-.8 1.7-1.7 2.6-3 3 .6-3.1-.3-5.4-2.3-7.4.1 3.8-4.6 6.6-4.6 12.1 0 3.6 2.9 6.4 7 6.4z",
    "code": "M8.5 7 3.5 12l5 5M15.5 7l5 5-5 5M13.5 4.5l-3 15",
    "bars": "M4 20h16M7 16.5V11M12 16.5V6M17 16.5v-3.5",
    "bookmark": "M7 3.5h10a1 1 0 0 1 1 1v16l-6-4-6 4v-16a1 1 0 0 1 1-1z",
    "building": "M5 21V4.5a1 1 0 0 1 1-1h9a1 1 0 0 1 1 1V21M16 10h2.5a1 1 0 0 1 1 1v10M3 21h18M8.5 7.5h1M11.5 7.5h1M8.5 11h1M11.5 11h1M8.5 14.5h1M11.5 14.5h1",
    "pin": "M12 21s-6.5-5.6-6.5-11.2a6.5 6.5 0 0 1 13 0C18.5 15.4 12 21 12 21zM12 12.3a2.4 2.4 0 1 0 0-4.8 2.4 2.4 0 0 0 0 4.8z",
    "calendar": "M5.5 5h13A1.5 1.5 0 0 1 20 6.5v12a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 18.5v-12A1.5 1.5 0 0 1 5.5 5zM4 10h16M8.5 3v4M15.5 3v4",
    "users": "M15.5 20v-1.2a3.8 3.8 0 0 0-3.8-3.8H6.3a3.8 3.8 0 0 0-3.8 3.8V20M9 11.5a3.6 3.6 0 1 0 0-7.2 3.6 3.6 0 0 0 0 7.2zM21.5 20v-1.2a3.8 3.8 0 0 0-2.8-3.7M15.8 4.5a3.6 3.6 0 0 1 0 6.9",
    "star": "M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z",
    "repo": "M5.5 18.5V5A1.5 1.5 0 0 1 7 3.5h11.5v13H7.3a1.8 1.8 0 0 0 0 3.5h11.2",
    "arrow": "M8 16 16 8M9.5 8H16v6.5",
}


# ---------------------------------------------------------------- data

def get(url, body=None):
    headers = {"User-Agent": f"{USER}-profile", "Accept": "application/vnd.github+json"}
    if TOKEN and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {TOKEN}"
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(), r.headers.get("Content-Type", "")


def api(path):
    return json.loads(get("https://api.github.com" + path)[0])


def fetch():
    user = api(f"/users/{USER}")
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
        if not batch:
            break
        repos += batch
        page += 1
    languages = {}
    for r in repos:
        if r["fork"]:
            continue
        for lang, size in api(f"/repos/{USER}/{r['name']}/languages").items():
            languages[lang] = languages.get(lang, 0) + size
    query = ("query($login:String!){user(login:$login){contributionsCollection{"
             "contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}")
    body = json.dumps({"query": query, "variables": {"login": USER}}).encode()
    cal = json.loads(get("https://api.github.com/graphql", body)[0])
    weeks = cal["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [[d["date"], d["contributionCount"]] for w in weeks for d in w["contributionDays"]]
    img, ctype = get(user["avatar_url"] + ("&" if "?" in user["avatar_url"] else "?") + "s=240")
    avatar = f"data:{ctype.split(';')[0] or 'image/png'};base64,{base64.b64encode(img).decode()}"
    keep = ("name", "description", "language", "stargazers_count", "forks_count", "topics",
            "homepage", "fork", "archived", "pushed_at", "html_url")
    return {
        "user": {k: user[k] for k in ("login", "name", "created_at", "followers",
                                       "following", "public_repos")},
        "avatar": avatar,
        "repos": [{k: r.get(k) for k in keep} for r in repos],
        "languages": languages,
        "days": days,
    }


# ---------------------------------------------------------------- drawing helpers

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def mix(hex1, hex2, t):
    a = [int(hex1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def luminance(h):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def readable(color, theme):
    """Shift a brand colour until it reads on the card background."""
    if theme == "dark":
        c = mix(color, "#FFFFFF", 0.25)
        while luminance(c) < 0.30:
            c = mix(c, "#FFFFFF", 0.15)
    else:
        c = mix(color, "#000000", 0.2)
        while luminance(c) > 0.16:
            c = mix(c, "#000000", 0.15)
    return c


def fmt(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}".rstrip("0").rstrip(".") + "M"
    if n >= 10_000:
        return f"{n / 1000:.0f}k"
    if n >= 1000:
        return f"{n / 1000:.1f}".rstrip("0").rstrip(".") + "k"
    return str(n)


class Doc:
    """One SVG: collects glyph definitions and body elements."""

    def __init__(self, width, theme):
        self.w, self.t, self.c = width, theme, THEMES[theme]
        self.defs, self.extra_defs, self.body = {}, [], []

    def add(self, s):
        self.body.append(s)

    @staticmethod
    def width(s, weight, size, track=0.0):
        f = FONT[str(weight)]
        total, prev = 0, None
        for ch in s:
            if ch not in f["g"]:
                continue
            if prev is not None:
                total += f["k"].get(prev + ch, 0)
            total += f["g"][ch][0] + track * UPEM
            prev = ch
        if s:
            total -= track * UPEM
        return total * size / UPEM

    def text(self, s, weight, size, x, y, fill, anchor="start", track=0.0):
        f = FONT[str(weight)]
        if anchor != "start":
            wd = self.width(s, weight, size, track)
            x -= wd if anchor == "end" else wd / 2
        scale = size / UPEM
        uses, gx, prev = [], 0, None
        for ch in s:
            if ch not in f["g"]:
                continue
            if prev is not None:
                gx += f["k"].get(prev + ch, 0)
            adv, d = f["g"][ch]
            if d:
                gid = f"g{weight}-{ord(ch)}"
                self.defs[gid] = d
                uses.append(f'<use href="#{gid}" x="{gx:.0f}"/>')
            gx += adv + track * UPEM
            prev = ch
        self.add(f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({scale:.5f} {-scale:.5f})">'
                 f'{"".join(uses)}</g>')

    def wrap(self, s, weight, size, maxw, lines):
        words, out, cur = s.split(), [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if self.width(trial, weight, size) <= maxw:
                cur = trial
            else:
                out.append(cur)
                cur = wd
        out.append(cur)
        if len(out) > lines:
            out = out[:lines]
            while self.width(out[-1] + "…", weight, size) > maxw:
                out[-1] = out[-1].rsplit(" ", 1)[0]
            out[-1] += "…"
        return out

    def icon(self, name, x, y, size, color, width=1.8):
        s = size / 24
        self.add(f'<path d="{ICONS[name]}" transform="translate({x:.1f} {y:.1f}) scale({s:.4f})" fill="none" '
                 f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')

    def card(self, x, y, w, h, r=CARD_R):
        self.add(f'<rect x="{x + .5:.1f}" y="{y + .5:.1f}" width="{w - 1:.1f}" height="{h - 1:.1f}" rx="{r}" '
                 f'fill="{self.c["card"]}" stroke="{self.c["border"]}"/>')

    def heading(self, icon, title, y, right=None):
        self.icon(icon, 0, y - 19, 24, self.c["sub"])
        self.text(title, 600, 21, 34, y, self.c["title"])
        if right:
            strong, rest = right
            rw = self.width(rest, 400, 16)
            self.text(rest, 400, 16, W, y, self.c["sub"], anchor="end")
            self.text(strong, 600, 16, W - rw - 5, y, self.c["title"], anchor="end")

    def chip_width(self, label, size, color=None, weight=500):
        return 28 + (15 if color else 0) + self.width(label, weight, size)

    def chip(self, label, x, y, h, size, color=None, weight=500):
        pad, dot = 14, (15 if color else 0)
        w = self.chip_width(label, size, color, weight)
        if color:
            fill_op, stroke_op = (0.14, 0.45) if self.t == "dark" else (0.10, 0.40)
            self.add(f'<rect x="{x + .5:.1f}" y="{y + .5:.1f}" width="{w - 1:.1f}" height="{h - 1}" rx="{h / 2}" '
                     f'fill="{color}" fill-opacity="{fill_op}" stroke="{color}" stroke-opacity="{stroke_op}"/>')
            self.add(f'<circle cx="{x + pad + 4:.1f}" cy="{y + h / 2:.1f}" r="4" fill="{color}"/>')
            fill = readable(color, self.t)
        else:
            self.add(f'<rect x="{x + .5:.1f}" y="{y + .5:.1f}" width="{w - 1:.1f}" height="{h - 1}" rx="{h / 2}" '
                     f'fill="none" stroke="{self.c["border"]}"/>')
            fill = self.c["title"]
        self.text(label, weight, size, x + pad + dot, y + h / 2 + size * 0.36, fill)
        return w

    def svg(self, height, label):
        defs = "".join(f'<path id="{k}" d="{v}"/>' for k, v in self.defs.items()) + "".join(self.extra_defs)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {height}" width="{self.w}" '
                f'height="{height}" role="img" aria-label="{esc(label)}"><defs>{defs}</defs>'
                f'{"".join(self.body)}</svg>\n')


# ---------------------------------------------------------------- sections

def hero(data, theme):
    d, u = Doc(W, theme), data["user"]
    c, H = d.c, 262
    d.card(0, 0, W, H, 18)
    cx, cy, r = 118, H / 2, 82
    d.extra_defs.append(f'<clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>')
    d.add(f'<circle cx="{cx}" cy="{cy}" r="{r + 5}" fill="none" stroke="{c["border"]}" stroke-width="2"/>')
    d.add(f'<image href="{data["avatar"]}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" '
          f'clip-path="url(#av)" preserveAspectRatio="xMidYMid slice"/>')

    x0 = 248
    d.text(u["name"] or u["login"], 700, 36, x0, 76, c["title"], track=-0.012)
    d.text("@" + u["login"], 400, 19, x0, 106, c["sub"])

    tags = list(CONFIG["tags"])
    if sum(n for _, n in data["days"][-30:]) > 0:
        tags.append("Active this month")
    x, y = x0, 126
    for tag in tags:
        w = d.chip_width(tag, 14)
        if x + w > W - 28:
            break
        d.chip(tag, x, y, 30, 14)
        x += w + 8

    joined = dt.date.fromisoformat(u["created_at"][:10])
    meta = [tuple(m) for m in CONFIG["meta"]] + [
        ("calendar", f"Joined {joined:%B %Y}"),
        ("users", f"{u['followers']} follower{'s' if u['followers'] != 1 else ''} · {u['following']} following"),
    ]
    x, y = x0, 196
    for icon, label in meta:
        w = 26 + d.width(label, 400, 15)
        if x + w > W - 28:
            x, y = x0, y + 30
        d.icon(icon, x, y - 15, 19, c["sub"])
        d.text(label, 400, 15, x + 26, y, c["sub"])
        x += w + 26
    assert y <= H - 18, "hero meta overflows"
    return d.svg(H, f"{u['name']} (@{u['login']}). " + ". ".join(m[1] for m in meta))


def stats(data, theme):
    d = Doc(W, theme)
    c, H, gap = d.c, 150, 16
    days = data["days"]
    tiles = [
        ("folder", fmt(data["user"]["public_repos"]), "PUBLIC REPOS"),
        ("pulse", fmt(sum(n for _, n in days)), "CONTRIBUTIONS"),
        ("flame", fmt(sum(1 for _, n in days if n > 0)), "ACTIVE DAYS"),
        ("code", fmt(len(data["languages"])), "LANGUAGES"),
    ]
    tw = (W - gap * 3) / 4
    for i, (icon, value, label) in enumerate(tiles):
        x = i * (tw + gap)
        d.card(x, 0, tw, H)
        mid = x + tw / 2
        d.icon(icon, mid - 12, 22, 24, c["sub"])
        d.text(value, 700, 40, mid, 96, c["title"], anchor="middle", track=-0.02)
        d.text(label, 500, 13, mid, 124, c["sub"], anchor="middle", track=0.09)
    return d.svg(H, ", ".join(f"{v} {l.lower()}" for _, v, l in tiles) + " in the last year")


def level(n):
    return 0 if n <= 0 else 1 if n <= 2 else 2 if n <= 5 else 3 if n <= 14 else 4


def contributions(data, theme):
    d = Doc(W, theme)
    c = d.c
    days = [(dt.date.fromisoformat(s), n) for s, n in data["days"]]
    total = sum(n for _, n in days)
    d.heading("bars", "Contributions", 28, (fmt(total), "in the last year"))

    top, pad, gx0 = 48, 24, 64
    offset = (days[0][0].weekday() + 1) % 7  # columns start on Sunday
    cols = math.ceil((len(days) + offset) / 7)
    pitch = (W - gx0 - pad) / cols
    cell = pitch - 3.6
    gy0 = top + 50
    H = gy0 + 7 * pitch + 58

    d.card(0, top, W, H - top)
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        d.text(name, 400, 12, pad, gy0 + row * pitch + cell * 0.78, c["faint"])

    for i, (day, n) in enumerate(days):
        col, row = divmod(i + offset, 7)
        x, y = gx0 + col * pitch, gy0 + row * pitch
        d.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="3" '
              f'fill="{c["heat"][level(n)]}"/>')

    # month labels: a column gets one when its first day starts a new month
    prev_month, last_col = None, -9
    for col in range(cols):
        i = max(col * 7 - offset, 0)
        if i >= len(days):
            break
        month = days[i][0].month
        if month != prev_month:
            if col - last_col >= 3 and col <= cols - 2:
                d.text(f"{days[i][0]:%b}", 400, 12, gx0 + col * pitch, gy0 - 12, c["faint"])
                last_col = col
            prev_month = month

    fy = gy0 + 7 * pitch + 30
    d.text("Last 52 weeks of activity", 400, 13, pad, fy, c["faint"])
    lx = W - pad - d.width("More", 400, 12)
    d.text("More", 400, 12, lx, fy, c["faint"])
    lx -= 8
    for lv in range(4, -1, -1):
        lx -= 12
        d.add(f'<rect x="{lx:.1f}" y="{fy - 10:.1f}" width="11" height="11" rx="2.5" fill="{c["heat"][lv]}"/>')
        lx -= 3
    d.text("Less", 400, 12, lx - 5, fy, c["faint"], anchor="end")
    active = sum(1 for _, n in days if n > 0)
    return d.svg(round(H), f"Contribution graph: {total} contributions on {active} days in the last year")


def stack(data, theme):
    d = Doc(W, theme)
    c = d.c
    d.heading("code", "Tech stack & languages", 28)
    top, ch, gap = 48, 300, 16
    lw = (W - gap) / 2

    # left: core technologies
    d.card(0, top, lw, ch)
    d.text("CORE TECHNOLOGIES", 600, 13, 24, top + 38, c["sub"], track=0.09)
    x, y = 24, top + 58
    for label, color in CONFIG["stack"]:
        w = d.chip_width(label, 14, color)
        if x + w > lw - 24:
            x, y = 24, y + 44
        if y + 32 > top + ch - 20:
            print(f"stack card full, skipped from: {label}", file=sys.stderr)
            break
        d.chip(label, x, y, 32, 14, color)
        x += w + 10

    # right: language donut
    rx0 = lw + gap
    d.card(rx0, top, lw, ch)
    langs = sorted(data["languages"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs) or 1
    shown = [(k, v / total, LINGUIST.get(k, "#8B949E")) for k, v in langs[:5]]
    rest = 1 - sum(s for _, s, _ in shown)
    if rest > 0.0005:
        shown.append(("Other", rest, c["other"]))

    cx, cy, r, sw = rx0 + 24 + 82, top + 132, 72, 22
    circ = 2 * math.pi * r
    d.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c["heat"][0]}" stroke-width="{sw}"/>')
    acc = 0.0
    for name, share, color in shown:
        seg = max(share * circ - 2, 0.8)
        d.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="{sw}" '
              f'stroke-dasharray="{seg:.2f} {circ:.2f}" stroke-dashoffset="{-acc * circ:.2f}" '
              f'transform="rotate(-90 {cx} {cy})"/>')
        acc += share
    d.text(str(len(langs)), 700, 28, cx, cy + 6, c["title"], anchor="middle")
    d.text("languages", 400, 13, cx, cy + 26, c["sub"], anchor="middle")

    lx, ly = rx0 + 214, top + 56
    for name, share, color in shown:
        d.add(f'<circle cx="{lx + 5}" cy="{ly - 5}" r="5" fill="{color}"/>')
        d.text(name, 500, 15, lx + 20, ly, c["title"])
        pct = f"{share * 100:.0f}%" if share >= 0.005 else "<1%"
        d.text(pct, 400, 15, W - 24, ly, c["sub"], anchor="end")
        ly += 34
    mb = total / 1_000_000
    d.text(f"Based on {mb:.1f} MB of code in public repositories", 400, 13, rx0 + 24, top + ch - 22, c["faint"])
    alt = "Tech stack: " + ", ".join(l for l, _ in CONFIG["stack"]) + ". Languages by bytes: " + \
          ", ".join(f"{n} {s * 100:.0f}%" for n, s, _ in shown)
    return d.svg(top + ch, alt)


def projects_header(data, theme):
    d = Doc(W, theme)
    own = sum(1 for r in data["repos"] if not r["fork"])
    d.heading("bookmark", "Notable projects", 28, (str(len(CONFIG["projects"])), f"picked from {own} repositories"))
    return d.svg(44, "Notable projects")


def project_card(data, theme, spec, side):
    repo = next(r for r in data["repos"] if r["name"] == spec["repo"])
    d = Doc(480, theme)
    c = d.c
    x0, cw, ch = (0 if side == "left" else 8), 472, 164
    d.card(x0, 0, cw, ch)
    title = spec.get("title", repo["name"])
    live = bool(repo.get("homepage"))
    badge_w = (d.width("Live demo", 500, 12) + 40) if live else 0
    d.icon("repo", x0 + 22, 20, 20, c["sub"])
    d.text(title, 600, 17, x0 + 50, 37, c["link"])
    if live:
        bx = x0 + cw - 22 - badge_w
        d.add(f'<rect x="{bx + .5:.1f}" y="18.5" width="{badge_w - 1:.1f}" height="25" rx="12.5" '
              f'fill="{c["live"]}" fill-opacity=".12" stroke="{c["live"]}" stroke-opacity=".45"/>')
        d.text("Live demo", 500, 12, bx + 12, 35.5, c["live"])
        d.icon("arrow", bx + badge_w - 26, 21.5, 18, c["live"], 2)
    assert d.width(title, 600, 17) < cw - 72 - badge_w, f"title too long: {title}"

    y = 70
    for line in d.wrap(spec.get("blurb") or repo.get("description") or "", 400, 14.5, cw - 44, 3):
        d.text(line, 400, 14.5, x0 + 22, y, c["sub"])
        y += 21

    fy = ch - 22
    fx = x0 + 22
    lang = repo.get("language")
    if lang:
        d.add(f'<circle cx="{fx + 5}" cy="{fy - 4.5}" r="5" fill="{LINGUIST.get(lang, "#8B949E")}"/>')
        d.text(lang, 400, 13, fx + 16, fy, c["sub"])
        fx += 16 + d.width(lang, 400, 13) + 20
    d.icon("star", fx, fy - 14, 17, c["sub"])
    d.text(str(repo.get("stargazers_count", 0)), 400, 13, fx + 22, fy, c["sub"])
    pushed = dt.date.fromisoformat(repo["pushed_at"][:10])
    d.text(f"Updated {pushed:%b %Y}", 400, 13, x0 + cw - 22, fy, c["faint"], anchor="end")
    return d.svg(ch + 16, f"{title}: {spec.get('blurb') or repo.get('description') or ''}")


# ---------------------------------------------------------------- main

def main():
    args = sys.argv[1:]
    if "--snapshot" in args:
        data = json.loads(Path(args[args.index("--snapshot") + 1]).read_text(encoding="utf-8"))
    else:
        data = fetch()
        if "--save" in args:
            Path(args[args.index("--save") + 1]).write_text(json.dumps(data), encoding="utf-8")
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        files = {
            "hero": hero(data, theme),
            "stats": stats(data, theme),
            "contributions": contributions(data, theme),
            "stack": stack(data, theme),
            "projects": projects_header(data, theme),
        }
        for i, spec in enumerate(CONFIG["projects"]):
            files[f"project-{i + 1}"] = project_card(data, theme, spec, "left" if i % 2 == 0 else "right")
        for name, svg in files.items():
            (OUT / f"{name}-{theme}.svg").write_text(svg, encoding="utf-8")
    print(f"wrote {len(files) * 2} SVGs to {OUT}")


if __name__ == "__main__":
    main()
