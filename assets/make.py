"""Draws every picture in the README. Standard library only.

    python3 assets/make.py

Fonts (Bricolage Grotesque, JetBrains Mono) are under the SIL Open Font License. They are embedded,
because GitHub shows SVG images without access to outside files. Moving parts stop for people who
ask their computer for less motion, and every picture still makes sense when it is still.
"""
import base64
import html
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
BG, CARD, LINE, CREAM, DIM, HOT, DEEP, GOOD = (
    "#0D0D0F", "#19191D", "#34343B", "#F4F1EA", "#A39E94", "#FF8A3D", "#B4501A", "#8FD694")


def fonts():
    css = ""
    for name in ("display", "mono"):
        data = base64.b64encode((HERE / "fonts" / (name + ".woff2")).read_bytes()).decode()
        css += "@font-face{font-family:%s;src:url(data:font/woff2;base64,%s) format('woff2')}" % (name, data)
    return css + (".d{font-family:display,system-ui,sans-serif;font-weight:800}"
                  ".m{font-family:mono,ui-monospace,monospace}"
                  "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")


def svg(w, h, label, body, css="", corner=28):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">'
            '<style>%s</style><defs><clipPath id="c"><rect width="%d" height="%d" rx="%d"/></clipPath></defs>'
            '<g clip-path="url(#c)"><rect width="%d" height="%d" fill="%s"/>%s</g></svg>\n'
            % (w, h, w, h, html.escape(label, True), fonts() + css, w, h, corner, w, h, BG, body))


def text(x, y, words, size, fill=CREAM, kind="m", extra=""):
    return '<text class="%s" x="%s" y="%s" font-size="%s" fill="%s" %s>%s</text>' % (
        kind, x, y, size, fill, extra, html.escape(words))


def clanker(prop="", eyes="open", colour=CREAM):
    """The mark, in a 160 x 200 box: a robot whose head is a speech bubble."""
    look = {"open": '<rect class="eye" x="48" y="58" width="14" height="24" rx="7"/><rect class="eye" x="98" y="58" width="14" height="24" rx="7"/>',
            "happy": '<path d="M44 76q11-16 22 0M94 76q11-16 22 0" fill="none" stroke="%s" stroke-width="8" stroke-linecap="round"/>' % BG}[eyes]
    return ('<g><path d="M80 24V8" stroke="{c}" stroke-width="7" stroke-linecap="round"/><circle class="lamp" cx="80" cy="7" r="8" fill="{hot}"/>'
            '<rect x="50" y="134" width="60" height="44" rx="12" fill="{hot}"/><path d="M62 156h36" stroke="{bg}" stroke-width="6" stroke-linecap="round"/>'
            '<path d="M50 146q-22 4-24 24M110 146q22 4 24 24" fill="none" stroke="{c}" stroke-width="8" stroke-linecap="round"/>'
            '<circle cx="62" cy="186" r="11" fill="{c}"/><circle cx="98" cy="186" r="11" fill="{c}"/>'
            '<path d="M34 24h92a20 20 0 0 1 20 20v52a20 20 0 0 1-20 20H78l-26 20v-20H34a20 20 0 0 1-20-20V44a20 20 0 0 1 20-20Z" fill="{c}"/>'
            '<g fill="{bg}">{look}</g><path d="M68 96h24" stroke="{bg}" stroke-width="6" stroke-linecap="round"/>{prop}</g>'
            ).format(c=colour, hot=HOT, bg=BG, look=look, prop=prop)


GLASS = '<g transform="translate(118 136) rotate(18)"><circle cx="14" cy="14" r="18" fill="none" stroke="%s" stroke-width="8"/><path d="M27 28l16 18" stroke="%s" stroke-width="9" stroke-linecap="round"/></g>' % (GOOD, GOOD)
STAMP = '<g transform="translate(116 150)"><circle cx="20" cy="20" r="22" fill="%s"/><path d="M10 21l8 8 14-17" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></g>' % (GOOD, BG)
PENCIL = '<g transform="translate(150 128) rotate(38)"><path d="M0 0h16v42l-8 14-8-14Z" fill="%s"/><path d="M0 0h16v9H0Z" fill="%s"/></g>' % (GOOD, CREAM)
LIFE = (".eye{transform-box:fill-box;transform-origin:50% 50%;animation:bl 4.6s infinite}@keyframes bl{0%,94%,100%{transform:none}97%{transform:scaleY(.1)}}"
        ".lamp{animation:la 1.6s steps(1) infinite}@keyframes la{50%{opacity:.35}}")


def logo():
    return svg(256, 256, "X-helper logo: a robot whose head is a speech bubble",
               '<rect width="256" height="256" fill="#1E1E23"/><g transform="translate(43 26) scale(1.06)">%s</g>' % clanker(), LIFE, 58)


def hero():
    w, h, floor = 1280, 600, 520
    out = [text(60, 118, "Robots do the homework.", 76, CREAM, "d"), text(60, 200, "You press Post.", 76, HOT, "d"),
           text(63, 250, "A Claude Code skill for running your own X account.", 23, DIM)]
    out.append('<rect x="60" y="%d" width="900" height="16" rx="8" fill="%s"/><path class="belt" d="M72 %dH948" stroke="%s" '
               'stroke-width="4" stroke-dasharray="22 18"/>' % (floor, LINE, floor + 8, DIM))
    for i, (x, prop, job) in enumerate([(110, GLASS, "finds the news"), (410, STAMP, "checks the facts"), (710, PENCIL, "suggests openings")]):
        out.append('<g transform="translate(%d 322)"><g class="bob" style="animation-delay:%.1fs">%s</g></g>' % (x, i * -0.5, clanker(prop)))
        out.append(text(x + 80, 570, job, 20, CREAM, "m", 'text-anchor="middle"'))
    # the draft: rides the belt behind the robots' feet, then drops into your tray
    out.append('<g class="ride"><g transform="translate(0 446)"><rect width="66" height="74" rx="8" fill="%s" stroke="%s" stroke-width="5"/>'
               '<path d="M14 22h38M14 37h38M14 52h22" stroke="%s" stroke-width="5" stroke-linecap="round"/></g></g>' % (CREAM, BG, DEEP))
    out.append('<g class="push"><rect x="1000" y="398" width="220" height="92" rx="46" fill="%s"/>%s</g>'
               % (HOT, text(1110, 458, "Post", 46, BG, "d", 'text-anchor="middle"')))
    out.append('<path class="tap" d="M1162 462l0 62 16-14 12 27 14-6-12-27h21Z" fill="%s" stroke="%s" stroke-width="5" stroke-linejoin="round"/>' % (CREAM, BG))
    out.append(text(1110, 570, "only you do this", 20, HOT, "m", 'text-anchor="middle"'))
    css = LIFE + (
        ".bob{animation:bo 1.9s ease-in-out infinite}@keyframes bo{50%{transform:translateY(-7px)}}"
        ".belt{animation:be 1s linear infinite}@keyframes be{to{stroke-dashoffset:-40px}}"
        ".ride{transform:translateX(894px);animation:ri 8s linear infinite}@keyframes ri{0%{transform:translateX(30px);opacity:0}4%{opacity:1}74%{transform:translateX(894px);opacity:1}86%{transform:translateX(894px);opacity:1}90%,100%{transform:translateX(894px);opacity:0}}"
        ".tap{animation:ta 8s ease-in-out infinite}@keyframes ta{0%,72%{transform:translate(34px,6px)}80%{transform:none}83%{transform:translate(-3px,-5px)}86%{transform:none}100%{transform:translate(34px,6px)}}"
        ".push{transform-box:fill-box;transform-origin:50% 50%;animation:pu 8s infinite}@keyframes pu{0%,81%,88%,100%{transform:none}84%{transform:scale(.93)}}")
    return svg(w, h, "Robots do the homework. You press Post. One robot finds the news, one checks the facts and one suggests openings. "
               "A draft rides past them to a Post button that only you press.", "".join(out), css)


def appear(at, body, total=14):
    """Show `body` from second `at` until the loop ends. With motion off it is simply visible."""
    a = 100 * at / total
    return '<g style="animation:s%d %ds infinite">%s</g>' % (round(at * 10), total, body), \
        "@keyframes s%d{0%%,%.2f%%{opacity:0;transform:translateY(8px)}%.2f%%,97%%{opacity:1;transform:none}100%%{opacity:0}}" % (round(at * 10), a, a + 2.2)


def demo():
    w, h = 1100, 700
    parts, css = [], LIFE
    base = ['<rect x="0" y="0" width="1100" height="54" fill="%s"/>' % CARD] + [
        '<circle cx="%d" cy="27" r="8" fill="%s"/>' % (34 + i * 26, c) for i, c in enumerate((HOT, "#E9C46A", GOOD))]
    base.append(text(550, 34, "Claude Code", 19, DIM, "m", 'text-anchor="middle"'))

    def option(y, name, line, note):
        return ('<rect x="110" y="%d" width="930" height="76" rx="12" fill="%s"/>' % (y, CARD)
                + text(134, y + 31, name, 17, HOT) + text(134, y + 58, line, 20) + text(1016, y + 31, note, 16, DIM, "m", 'text-anchor="end"'))

    base.append(text(40, 104, "> /x-desk reply", 23, HOT))
    base.append(text(62, 142, '"Just run 20 agents in parallel"', 21) + text(478, 142, "me: lol no", 21, GOOD))
    steps = [
        (0.6, '<g transform="translate(36 178) scale(.34)">%s</g>' % clanker() + text(110, 206, "REPLY", 23, GOOD, "d") + text(196, 206, "You have a true result for this one.", 20)),
        (1.5, option(238, "1  your result", "Tried 5, once. 18 of 60 results. A shared fetch limit didn't help.", "from ideas.md")),
        (2.4, option(326, "2  add something", "What checks the output of all 20?", "a real question")),
        (3.3, option(414, "3  human", "My usage limit just felt a chill.", "a joke")),
        (4.8, '<rect x="110" y="326" width="930" height="76" rx="12" fill="none" stroke="%s" stroke-width="4"/>' % HOT),
        (5.8, text(40, 546, "you, on X:", 20, DIM) + '<rect x="176" y="514" width="690" height="54" rx="27" fill="%s"/>' % CREAM
         + text(204, 548, "ok but what checks the output of all 20??", 21, BG)),
        (6.8, '<rect x="886" y="514" width="154" height="54" rx="27" fill="%s"/>' % HOT + text(963, 550, "Reply", 25, BG, "d", 'text-anchor="middle"')),
    ]
    for at, body in steps:
        part, frames = appear(at, body)
        parts.append(part)
        css += frames
    parts.append('<path d="M40 616H1060" stroke="%s" stroke-width="2"/>' % LINE)
    parts.append(text(40, 656, "It suggests. You rewrite and send. An example, shortened.", 19, DIM))
    return svg(w, h, "Example. You paste a post saying just run 20 agents in parallel, and your view: lol no. It says reply, and offers three "
               "options: your own result, a question, a joke. You pick the question, reword it and send it yourself.", "".join(base + parts), css, 20)


def loop():
    """Two lanes: what Claude does and what you do."""
    w, h, top, low = 1280, 400, 132, 288
    steps = [("Find", "news worth a post", 0), ("Pick", "what you care about", 1), ("Dig", "facts and 3 openings", 0), ("Write", "in your own words", 1),
             ("Check", "claims and secrets", 0), ("Post", "and talk to people", 1), ("Count", "what beat normal", 0)]
    xs = [190 + i * 163 for i in range(len(steps))]
    out = ['<rect x="0" y="0" width="1280" height="210" fill="%s"/>' % CARD, text(34, 44, "Claude", 25, CREAM, "d"), text(34, 376, "You", 25, HOT, "d")]
    d = "M%d %d" % (xs[0], top)
    for i in range(1, len(steps)):
        y0, y1 = (low if steps[i - 1][2] else top), (low if steps[i][2] else top)
        mid = (xs[i - 1] + xs[i]) / 2
        d += "C%s %d %s %d %d %d" % (mid, y0, mid, y1, xs[i], y1)
    out.append('<path d="%s" fill="none" stroke="%s" stroke-width="5"/><path class="flow" d="%s" fill="none" stroke="%s" stroke-width="5" '
               'stroke-dasharray="14 26" stroke-linecap="round"/>' % (d, LINE, d, HOT))
    for x, (name, sub, you) in zip(xs, steps):
        y = low if you else top
        out.append('<rect x="%d" y="%d" width="112" height="52" rx="26" fill="%s"/>' % (x - 56, y - 26, HOT if you else CREAM))
        out.append(text(x, y + 9, name, 25, BG, "d", 'text-anchor="middle"'))
        out.append(text(x, y + 56 if you else y - 42, sub, 15, DIM, "m", 'text-anchor="middle"'))
    return svg(w, h, "Claude finds news, you pick. Claude digs out the facts, you write. Claude checks, you post. Claude counts what worked.",
               "".join(out), ".flow{animation:fl 1.6s linear infinite}@keyframes fl{to{stroke-dashoffset:-40px}}")


def radar():
    """Headlines from a real run on 25 December 2026, cut to fit."""
    rows = [("Claude developer blog", "Getting the most out of Opus 5.6"), ("Latent Space", "Agent Oversight at OpenAI, Anthropic and Thinking Machines"),
            ("Claude changelog", "Better time estimates in Opus 5.6 and Sonnet 5.6"), ("Hacker News", "OpenAI Codex now refuses to compose original music..."),
            ("Simon Willison", "llm-anthropic 0.32")]
    w, h, css = 1100, 520, ".sweep{transform-origin:930px 150px;animation:sw 5s linear infinite}@keyframes sw{to{transform:rotate(360deg)}}"
    out = [text(40, 70, "$ python3 radar.py", 25, HOT), text(40, 118, "12 sources. Nothing twice.", 38, CREAM, "d")]
    out.append('<g transform="translate(158 -10) scale(.83)"><g fill="none" stroke="%s" stroke-width="3">%s</g><path class="sweep" d="M930 150L930 50A100 100 0 0 1 1000 79Z" fill="%s" opacity=".5"/>'
               % (LINE, "".join('<circle cx="930" cy="150" r="%d"/>' % r for r in (100, 66, 32)), HOT))
    out += ['<circle class="lamp" style="animation-delay:-%.1fs" cx="%d" cy="%d" r="6" fill="%s"/>' % (i * .5, x, y, GOOD) for i, (x, y) in enumerate([(965, 98), (880, 178), (985, 190)])] + ['</g>']
    for i, (source, title) in enumerate(rows):
        y = 238 + i * 50
        out.append(text(40, y, ">", 21, HOT) + text(76, y, title, 21) + ('<path d="M40 %dH1060" stroke="%s" stroke-width="1.5"/>' % (y + 17, LINE)))
        out.append(text(1060, y, source, 16, DIM, "m", 'text-anchor="end"'))
    out.append(text(40, 496, "Five of the top ten from a real run, 25 December 2026. Shortened.", 17, DIM))
    return svg(w, h, "A real radar run. Five of the headlines, from Claude's blog, Latent Space, the Claude changelog, Hacker News and Simon Willison.", "".join(out), css + LIFE, 20)


def main():
    for name, draw in (("logo", logo), ("hero", hero), ("demo", demo), ("loop", loop), ("radar", radar)):
        (HERE / (name + ".svg")).write_text(draw(), encoding="utf-8")
        print("wrote", name + ".svg")


if __name__ == "__main__":
    main()
