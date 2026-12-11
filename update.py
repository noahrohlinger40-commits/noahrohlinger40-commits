"""Regenerate card-dark.svg, card-light.svg and the README activity section.

Stdlib only. Run from the repo root: python update.py  (or --selftest).
Any failed fetch exits non-zero before anything is written.
The card is one still banner in the portfolio site's look: Schibsted Grotesk (embedded
from fonts/, OFL) and its forest and sage colours, with photo.jpg in a ring on the left
when it exists and the headline and his line on the right. GitHub shows it about 318 px
wide on a phone, so every word is sized to stay at least 12 px there.
"""

# Contents (search for the number, like "# 2.", to jump there):
#   1. Settings
#   2. Activity from the GitHub API
#   3. Drawing the banner
#   4. Selftest and command line

import base64
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape


# 1. Settings


USER = "noahrohlinger40-commits"
PROFILE = USER  # the profile repo shares the user name
START, END = "<!-- activity:start -->", "<!-- activity:end -->"
SANS = "'Schibsted Grotesk', 'Segoe UI', Arial, sans-serif"
FONTS = [("Schibsted Grotesk", 800, "grotesk-800"), ("Schibsted Grotesk", 500, "grotesk-500")]

THEMES = {  # the site's tokens (site.css)
    "light": dict(bg="#F5F6F1", line="#D3DACE", ink="#13201A", acc="#1E6B47"),
    "dark": dict(bg="#0C1511", line="#243229", ink="#E6ECE4", acc="#8CC9A6"),
}
HEADLINE = ("I'm Noah, and", "this is what I've", "built so far.")
BIO = ("IT major, Data Analytics", "minor at Florida State,", "looking for 2027",
       "internships in IT support,", "infrastructure, data or AI.")


# 2. Activity from the GitHub API


def rel(then, now):
    d = (now.date() - then.date()).days
    if d <= 0:
        return "today"
    if d == 1:
        return "yesterday"
    if d < 7:
        return f"{d} days ago"
    if d < 30:
        w = d // 7
        return f"{w} week{'s' * (w != 1)} ago"
    m = d // 30
    return f"{m} month{'s' * (m != 1)} ago"


def replace_between(text, body):
    a, b = text.index(START) + len(START), text.index(END)
    if a > b:
        raise ValueError("markers out of order")
    return text[:a] + "\n" + body + "\n" + text[b:]


def get(path):
    h = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if os.environ.get("GITHUB_TOKEN"):
        h["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]

    url = "https://api.github.com" + path
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return json.load(r)


def ts(s):
    # same clock as now
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def title(name, tag):
    """Release title without the leading tag or any em dash."""
    name = (name or "").strip()
    if name.startswith(tag):
        name = name[len(tag):].lstrip(" —-:")
    return name.replace("—", "-")


def fetch():
    repos = [
        r["name"]
        for r in get(f"/users/{USER}/repos?per_page=100&type=owner")
        if not r["fork"] and r["name"] != PROFILE
    ]

    releases = []
    for n in repos:
        for r in get(f"/repos/{USER}/{n}/releases?per_page=3"):
            if not r["draft"] and r.get("published_at"):
                releases.append(dict(
                    repo=n,
                    tag=r["tag_name"],
                    name=title(r["name"], r["tag_name"]),
                    url=r["html_url"],
                    when=ts(r["published_at"]),
                ))
    releases.sort(key=lambda r: r["when"], reverse=True)

    # Commit search covers every public repo he commits to (Matchob included), newest first.
    found = get(f"/search/commits?q=author:{USER}&sort=author-date&order=desc&per_page=30")
    commits = []
    for c in found["items"]:
        msg = c["commit"]["message"].split("\n")[0].strip().replace("—", "-")
        if not msg.startswith("Merge") and c["repository"]["name"] != PROFILE:
            commits.append(dict(
                msg=msg,
                repo=c["repository"]["name"],
                url=c["html_url"],
                when=ts(c["commit"]["author"]["date"]),
            ))

    return dict(releases=releases, commits=commits[:5])


def activity(d, now):
    items = [
        (r["when"], f"- **[{r['repo']}]({r['url']}) {r['tag']}**"
                    f"{': ' + r['name'] if r['name'] else ''} · {rel(r['when'], now)}")
        for r in d["releases"]
    ]
    items += [
        (c["when"], f"- {c['msg']} · [{c['repo']}]({c['url']}) · {rel(c['when'], now)}")
        for c in d["commits"]
    ]

    # Only the 3 newest, so a first visit stays short.
    items.sort(key=lambda item: item[0], reverse=True)
    out = [line for _, line in items[:3]]

    return "\n".join(out + ["", "_Updated daily by a GitHub Action._"])


# 3. Drawing the banner


def fontface(fonts):
    return "".join(
        f"@font-face{{font-family:'{fam}';font-weight:{w};"
        f"src:url(data:font/woff2;base64,{base64.b64encode(fonts[f]).decode()}) "
        f"format('woff2')}}"
        for fam, w, f in FONTS
        if f in fonts
    )


def banner(theme, fonts=None, photo=None):
    """His photo in a ring on the left, the headline and his line on the right."""
    t = THEMES[theme]
    # banner size, the photo's centre and radius, where the words start, the first baseline
    W, H, PX, PY, R, TX, TY = 660, 388, 150, 194, 110, 294, 72

    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">',
        "<title>Noah Rohlinger: IT student at Florida State</title>",
        f"<style>{fontface(fonts or {})}.s{{font-family:{SANS}}}</style>",
        f'<defs><clipPath id="ph"><circle cx="{PX}" cy="{PY}" r="{R}"/></clipPath></defs>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{t["bg"]}" '
        f'stroke="{t["line"]}"/>',
        # the ring; its accent fill shows only when there is no photo.jpg
        f'<circle cx="{PX}" cy="{PY}" r="{R + .75}" fill="{t["acc"]}" stroke="{t["line"]}" '
        'stroke-width="1.5"/>',
    ]

    if photo:
        o.append(
            f'<image href="data:image/jpeg;base64,{base64.b64encode(photo).decode()}" '
            f'x="{PX - R}" y="{PY - R}" width="{2 * R}" height="{2 * R}" clip-path="url(#ph)"/>'
        )

    o.append(
        f'<text class="s" font-size="44" font-weight="800" letter-spacing="-0.7" '
        f'fill="{t["ink"]}">'
        + "".join(
            f'<tspan x="{TX}" y="{TY + 48 * i}">{escape(s)}</tspan>'
            for i, s in enumerate(HEADLINE)
        )
        + "</text>"
    )
    o.append(
        f'<text class="s" font-size="25" font-weight="500" fill="{t["ink"]}">'
        + "".join(
            f'<tspan x="{TX}" y="{TY + 142 + 32 * i}">{escape(s)}</tspan>'
            for i, s in enumerate(BIO)
        )
        + "</text>"
    )

    o.append("</svg>")
    return "\n".join(o) + "\n"


# 4. Selftest and command line


def selftest():
    now = datetime(2026, 10, 29, 12, tzinfo=timezone.utc)
    for days, want in [(0, "today"), (1, "yesterday"), (3, "3 days ago"), (7, "1 week ago"),
                       (15, "2 weeks ago"), (30, "1 month ago"), (95, "3 months ago")]:
        got = rel(now - timedelta(days=days), now)
        assert got == want, (days, got)

    # an evening commit in Florida is the 29th in UTC
    assert rel(ts("2026-10-28T22:30:00-04:00"), now) == "today"

    src = f"a\n{START}\nold\n{END}\nb\n"
    assert replace_between(src, "new") == f"a\n{START}\nnew\n{END}\nb\n"
    assert replace_between(replace_between(src, "x"), "YYY").count("YYY") == 1

    assert title("v1.2.0 — A guard", "v1.2.0") == "A guard" and title("v1.0", "v1.0") == ""
    assert title("Notes from 2014", "v2") == "Notes from 2014"

    # only the 3 newest items, releases and commits mixed by date
    days = [now - timedelta(days=n) for n in range(7)]
    d = dict(
        releases=[dict(repo="R", tag=f"v{n}", name="", url="u", when=days[n]) for n in (1, 5)],
        commits=[dict(msg=f"c{n}", repo="C", url="u", when=days[n]) for n in (0, 2, 3, 4, 6)],
    )
    items = [x for x in activity(d, now).splitlines() if x.startswith("- ")]
    assert len(items) == 3, len(items)
    assert items[0].startswith("- c0") and "v1" in items[1] and items[2].startswith("- c2")

    try:
        replace_between("no markers", "x")
        raise AssertionError("missing markers must raise")
    except ValueError:
        pass

    for theme in THEMES:
        for photo in (None, b"jpg"):
            s = banner(theme, photo=photo)
            assert s.startswith("<svg") and s.endswith("</svg>\n")
            assert all(f">{escape(line)}</tspan>" in s for line in HEADLINE + BIO)
            assert ("<image" in s) == bool(photo)
            # a still banner: no map, no wires, no animation
            assert "<line" not in s and "<path" not in s and "animation" not in s

    print("selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()

    now = datetime.now(timezone.utc)
    d = fetch()  # raises on any failure, before anything is written

    fonts = {f: open(f"fonts/{f}.woff2", "rb").read() for _, _, f in FONTS}
    photo = open("photo.jpg", "rb").read() if os.path.exists("photo.jpg") else None
    readme = replace_between(open("README.md", encoding="utf-8").read(), activity(d, now))

    for theme in THEMES:
        with open(f"card-{theme}.svg", "w", encoding="utf-8", newline="\n") as f:
            f.write(banner(theme, fonts, photo))

    with open("README.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(readme)


if __name__ == "__main__":
    main()
