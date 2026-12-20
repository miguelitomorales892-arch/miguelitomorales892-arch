"""Draw the most recent 30 days of the public GitHub contribution calendar."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.tip = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "data-date" in a and "data-level" in a:
            self.days[date.fromisoformat(a["data-date"])] = a["id"]
        if tag == "tool-tip":
            self.tip = a.get("for")

    def handle_data(self, data):
        m = re.match(r"(No|[0-9,]+) contributions?\b", data.strip(), re.I)
        if self.tip and m:
            count = m[1].replace(",", "")
            self.counts[self.tip] = 0 if count.lower() == "no" else int(count)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tip = None

    def recent(self):
        end = max(self.days)
        if abs((date.today() - end).days) > 2:
            raise ValueError("Calendar is stale")
        days = [end - timedelta(days=i) for i in range(29, -1, -1)]
        return [(day, self.counts[self.days[day]]) for day in days]


def render(records, small=False):
    width, height = (800, 226) if small else (1200, 184)
    gold, white = "#ffdb8d", "#fff3d5"
    start, last = records[0][0], records[-1][0]
    high = max(1, max(n for _, n in records))
    total = sum(n for _, n in records)
    items = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
<title>{total} contributions · {start} – {last}</title>
<defs>
<clipPath id="clip"><rect width="{width}" height="{height}" rx="22"/></clipPath>
<linearGradient id="night" x2="0.9" y2="0.3"><stop stop-color="#315851"/><stop offset="1" stop-color="#122d30"/></linearGradient>
<linearGradient id="bars" x2="0" y2="1"><stop stop-color="#fff0af"/><stop offset="1" stop-color="#da9235"/></linearGradient>
<path id="star" d="M0-8Q1-1 6 0Q1 1 0 8Q-1 1-6 0Q-1-1 0-8" fill="#ffe19d"/>
</defs>
<g clip-path="url(#clip)" font-family="Segoe UI,Arial,sans-serif">
<rect width="{width}" height="{height}" fill="url(#night)"/>"""]
    add = items.append
    def label(x, y, text, size, color=white, weight=500, anchor="start", space=0):
        add(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" letter-spacing="{space}">{text}</text>')

    if not small:
        add("""<circle cx="93" cy="93" r="55" fill="#ffc975"/>
<circle cx="93" cy="93" r="61" fill="none" stroke="#efb962" opacity=".6"/>
<path fill="#928465" d="M0 98L18 84L48 98L85 72L119 96L147 82L198 117L194 184H0Z"/>
<path fill="#447268" d="M0 102L46 116L121 87L163 110L192 100L225 137V184H0Z"/>
<path fill="#28524e" d="M0 125L38 110L79 129L136 117L184 139L229 145V184H0Z"/>
<path fill="#122f32" d="M0 144L51 128L103 141L145 132L228 184H0Z"/>
<g fill="#152e31" stroke-linejoin="round">
<path d="M56 69Q93 79 130 69L126 77Q92 85 60 77Z M61 87H125V92H61Z M70 78H77L74 128H65Z M109 78H116L121 128H112Z M90 78H96V89H90Z"/>
<path d="M43 142L68 121H116L157 151Z"/></g>
<path d="M59 70Q93 79 128 70M62 132H119M71 136H134M53 141H126M85 146H130M61 152H98M87 157H107" stroke="#ffe09e" fill="none" opacity=".8" stroke-width="1.7"/>
<path d="M8 57H65M126 48H177M111 53H156M6 64H36" stroke="#ffdf95" opacity=".65" stroke-width="2" stroke-linecap="round"/>
<use href="#star" x="26" y="32"/><use href="#star" x="172" y="71"/><use href="#star" x="138" y="17"/>""")
        label(213, 56, "CONTRIBUTIONS", 19, gold, 700, space=2.5)
        label(211, 112, str(total), 56, white, 700)
        label(211 + len(str(total)) * 33 + 14, 109, "/ 30 DAYS", 18, gold, 600, space=1)
        label(214, 147, f"{start:%m.%d}  —  {last:%m.%d}", 20, "#dbd9bd", 500, space=1.9)
        add('<path d="M457 35V149" stroke="#8fa18a" opacity=".55"/>')
        x, right, bottom, span = 496, 1164, 130, 86
    else:
        add('<use href="#star" x="36" y="36"/>')
        label(58, 46, f"{total} CONTRIBUTIONS", 26, gold, 700, space=1.2)
        label(766, 46, f"{start:%m.%d} — {last:%m.%d}", 25, white, anchor="end")
        x, right, bottom, span = 33, 767, 171, 87
    step = (right-x)/30
    for i in (0, .5, 1):
        add(f'<path d="M{x} {bottom-i*span}H{right}" stroke="#f2cb7a" opacity=".19" stroke-dasharray="3 6"/>')
    for i, (d, n) in enumerate(records):
        cx = x + (i+.5)*step
        h = max(5, round(n*span/high))
        fill = "url(#bars)" if n else "#63766a"
        add(f'<rect x="{cx-7:.1f}" y="{bottom-h}" width="14" height="{h}" fill="{fill}" rx="3"><title>{d} · {n}</title></rect>')
        if i in (0, 7, 14, 21, 29):
            align = "start" if i == 0 else "end" if i == 29 else "middle"
            label(x if not i else right if i == 29 else round(cx),bottom+32,f"{d:%m/%d}",21 if small else 17,"#e3dbc0",anchor=align)
    if high > 0 and total:
        idx = max(i for i, (_, n) in enumerate(records) if n == high)
        label(round(x+(idx+.5)*step),bottom-span-8,high,21 if small else 18,gold,700,"middle")
    add('</g></svg>')
    return "\n".join(items)+"\n"


if __name__ == "__main__":
    owner, dest = sys.argv[1:]
    if not re.fullmatch("[a-zA-Z0-9-]+", owner):
        raise ValueError("Invalid GitHub handle")
    req = Request(f"https://github.com/users/{owner}/contributions", headers={"Accept-Language":"en-US", "User-Agent":"ProfileCalendar/1.0"})
    calendar = Calendar()
    with urlopen(req, timeout=30) as response:
        calendar.feed(response.read().decode())
    records = calendar.recent()
    print(records[0][0], records[-1][0], sum(n for _, n in records))
    for mobile in (False, True):
        output = Path(dest) / ("gold-mobile.svg" if mobile else "gold.svg")
        output.write_text(render(records, mobile), encoding="utf-8", newline="\n")
