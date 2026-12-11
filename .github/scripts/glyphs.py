#!/usr/bin/env python3
"""Build glyphs.json (Inter outlines and kerning) for build.py.

Downloads Inter from the Fontsource package on jsDelivr, or reads the .woff
files from FONT_DIR if set. Needs fonttools and uharfbuzz.
Inter: SIL Open Font License 1.1, https://github.com/rsms/inter
"""
import io
import json
import os
import urllib.request
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

CDN = "https://cdn.jsdelivr.net/npm/@fontsource/inter@5/files"
EXTRA = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ·–…’×→↗"
CHARS = [chr(c) for c in range(32, 127)] + list(EXTRA)
KERN_CHARS = [chr(c) for c in range(32, 127)] + list("łó")


def woff(name):
    local = os.environ.get("FONT_DIR")
    if local:
        return (Path(local) / name).read_bytes()
    with urllib.request.urlopen(f"{CDN}/{name}", timeout=60) as r:
        return r.read()


def main():
    out = {}
    for w in (400, 500, 600, 700):
        fonts = []
        for sub in ("latin", "latin-ext"):
            tt = TTFont(io.BytesIO(woff(f"inter-{sub}-{w}-normal.woff")))
            tt.flavor = None
            buf = io.BytesIO()
            tt.save(buf)
            fonts.append((tt, hb.Font(hb.Face(buf.getvalue()))))
        upem = fonts[0][0]["head"].unitsPerEm
        glyphs = {}
        for ch in CHARS:
            for tt, _ in fonts:
                name = tt.getBestCmap().get(ord(ch))
                if name:
                    gs = tt.getGlyphSet()
                    pen = SVGPathPen(gs, ntos=lambda v: str(round(v)))
                    gs[name].draw(pen)
                    glyphs[ch] = [tt["hmtx"][name][0], pen.getCommands()]
                    break
        tt, font = fonts[0]
        cmap = tt.getBestCmap()
        kern = {}
        ks = [c for c in KERN_CHARS if ord(c) in cmap]
        for a in ks:
            for b in ks:
                buf = hb.Buffer()
                buf.add_str(a + b)
                buf.guess_segment_properties()
                hb.shape(font, buf, {"kern": True})
                delta = buf.glyph_positions[0].x_advance - tt["hmtx"][cmap[ord(a)]][0]
                if delta:
                    kern[a + b] = delta
        out[str(w)] = {"g": glyphs, "k": kern}
    out["upem"] = upem
    path = Path(__file__).with_name("glyphs.json")
    path.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"wrote {path} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
