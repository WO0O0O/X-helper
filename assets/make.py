"""Draws every picture in the README in the look of an X timeline. Standard library only.

    python3 assets/make.py

Accounts, posts and numbers in these pictures are made up, and each picture that shows one says so.
No X logo is used. Text uses the reader's own system font. Motion stops for people who ask their
computer for less of it, and every picture still makes sense when it is still.
"""
import html
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
BG, CARD, LINE, TEXT, DIM, BLUE, WHITE = "#000000", "#16181C", "#2F3336", "#E7E9EA", "#71767B", "#1D9BF0", "#FFFFFF"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
ICONS = {
    "reply": "M9 2C4.6 2 1 5.3 1 9.4s3.6 7.4 8 7.4h1v3.4c5-2.4 8-6.2 8-10.8C18 5.3 14.4 2 10 2Z",
    "repost": "M4 16V6h11M1 9l3-3 3 3M16 4v10H5M19 11l-3 3-3-3",
    "like": "M10 18S1.5 13 1.5 7.3C1.5 4.4 3.6 2.5 6 2.5c1.8 0 3.2 1 4 2.4.8-1.4 2.2-2.4 4-2.4 2.400 0 4.5 1.9 4.500 4.8C18.500 13 10 18 10 18Z",
    "views": "M3 19v-8M8 19V3M13 19v-6M18 19V8",
}


def svg(w, h, label, body, css=""):
    css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s" '
            'font-family="%s"><style>%s</style><rect width="%d" height="%d" rx="16" fill="%s"/>%s</svg>\n'
            % (w, h, w, h, html.escape(label, True), FONT, css, w, h, BG, body))


def text(x, y, words, size=30, fill=TEXT, weight=400, anchor="start"):
    return '<text x="%s" y="%s" font-size="%s" fill="%s" font-weight="%s" text-anchor="%s">%s</text>' % (
        x, y, size, fill, weight, anchor, html.escape(words))


def icon(name, x, y, colour=DIM, scale=1.3):
    return ('<path transform="translate(%d %d) scale(%s)" d="%s" fill="none" stroke="%s" stroke-width="1.6" '
            'stroke-linecap="round" stroke-linejoin="round"/>' % (x, y, scale, ICONS[name], colour))


def rule(y, w):
    return '<path d="M0 %dH%d" stroke="%s" stroke-width="1.5"/>' % (y, w, LINE)


def avatar(x, y, letter, colour):
    return '<circle cx="%d" cy="%d" r="30" fill="%s"/>%s' % (x, y, colour, text(x, y + 11, letter, 30, WHITE, 700, "middle"))


def post(y, letter, colour, name, meta, lines, counts=()):
    """One post in a 1000-wide column. `y` is its top edge."""
    out = [avatar(64, y + 56, letter, colour),
           '<text x="112" y="%d" font-size="28" fill="%s"><tspan fill="%s" font-weight="700">%s</tspan>  %s</text>'
           % (y + 46, DIM, TEXT, html.escape(name), html.escape(meta))]
    out += [text(112, y + 90 + i * 40, line) for i, line in enumerate(lines)]
    base = y + 90 + len(lines) * 40
    for i, (name_, count) in enumerate(zip(("reply", "repost", "like", "views"), counts)):
        x = 112 + i * 190
        out.append(icon(name_, x, base - 6) + text(x + 36, base + 15, count, 23, DIM))
    return "".join(out)


def button(x, y, words, w=140):
    return ('<rect x="%d" y="%d" width="%d" height="58" rx="29" fill="%s"/>%s'
            % (x, y, w, BLUE, text(x + w / 2, y + 39, words, 27, WHITE, 700, "middle")))


def appear(at, body, total=12):
    """Show `body` from second `at` until the loop ends. With motion off it is simply visible."""
    a, key = 100 * at / total, "s%d" % round(at * 10)
    return ('<g style="animation:%s %ds infinite">%s</g>' % (key, total, body),
            "@keyframes %s{0%%,%.2f%%{opacity:0}%.2f%%,97%%{opacity:1}100%%{opacity:0}}" % (key, a, a + 2))


def logo():
    return svg(256, 256, "X-helper logo: a reply bubble",
               '<path transform="translate(52 50) scale(8)" d="%s" fill="none" stroke="%s" stroke-width="1.6" stroke-linejoin="round"/>'
               % (ICONS["reply"], BLUE))


def hero():
    w = 1000
    out = post(8, "A", "#536471", "Example account", "@example · 40m",
               ["just run 20 agents in parallel"], ("41", "6", "310", "9.2K"))
    steps = [
        (1.0, rule(192, w) + post(196, "Y", BLUE, "You", "@you · now", ["ok but what checks the output of all 20?"], ("", "", "", ""))),
        (2.6, rule(392, w) + text(64, 446, "X-helper suggested it. You reworded it.", 27, DIM) + button(820, 410, "Reply")),
    ]
    css = ""
    for at, body in steps:
        part, frames = appear(at, body)
        out, css = out + part, css + frames
    out += rule(492, w) + text(500, 536, "You write the final words. You press Post. (Made-up example.)", 25, DIM, 400, "middle")
    return svg(w, 560, "Made-up example. A post says: just run 20 agents in parallel. Under it, your reply: ok but what checks the "
               "output of all 20? X-helper suggested it, you reworded it, and only you press Reply.", out, css)


def demo():
    w = 1000
    out = post(8, "A", "#536471", "Example account", "@example · 40m", ["just run 20 agents in parallel"]) + rule(166, w)
    out += text(34, 214, "You type:  /x-desk reply", 27, BLUE) + text(34, 254, "Your view:  lol no", 27, DIM)
    rows = [("REPLY. You have a true result for this one.", ""), ("1 · your result", "Tried 5 once. Only 2 were any use."),
            ("2 · a question", "What checks the output of all 20?"), ("3 · a joke", "My usage limit just felt a chill.")]
    css, y = "", 286
    for i, (tag, line) in enumerate(rows):
        if line:
            body = ('<rect x="24" y="%d" width="952" height="104" rx="16" fill="%s" stroke="%s" stroke-width="1.5"/>' % (y, CARD, LINE)
                    + text(50, y + 38, tag, 23, DIM) + text(50, y + 80, line))
            step = 120
        else:
            body, step = text(34, y + 28, tag, 27, TEXT, 700), 50
        part, frames = appear(0.8 + i * 1.1, body)
        out, css, y = out + part, css + frames, y + step
    out += text(500, y + 34, "It suggests. You rewrite and send. (Made-up example.)", 25, DIM, 400, "middle")
    return svg(w, y + 58, "Made-up example. You paste a post saying just run 20 agents in parallel, with your view: lol no. X-helper says "
               "reply and offers three options: your own result, a question, a joke.", out, css)


def loop():
    """Who does what, as a thread."""
    w = 1000
    steps = [("C", "Claude finds news worth a post"), ("Y", "You pick what you care about"), ("C", "Claude digs out facts and 3 openings"),
             ("Y", "You write it in your own words"), ("C", "Claude checks claims and secrets"), ("Y", "You post, and talk to people"),
             ("C", "Claude counts what beat your normal")]
    out = '<path d="M64 60V%d" stroke="%s" stroke-width="3"/>' % (60 + 88 * (len(steps) - 1), LINE)
    for i, (who, what) in enumerate(steps):
        y = 60 + i * 88
        out += avatar(64, y, who, BLUE if who == "Y" else "#536471") + text(116, y + 11, what, 31, TEXT, 700 if who == "Y" else 400)
    return svg(w, 60 + 88 * (len(steps) - 1) + 60, "Claude finds news, you pick. Claude digs out the facts, you write. Claude checks, "
               "you post. Claude counts what worked.", out)


def radar():
    """Headlines from a real run on 25 December 2026, cut to fit."""
    rows = [("Claude developer blog", "Getting the most out of Opus 5.6"), ("Latent Space", "Agent Oversight at OpenAI, Anthropic and others"),
            ("Claude changelog", "Better time estimates in Opus 5.6 and Sonnet 5.6"), ("Hacker News", "OpenAI Codex now refuses to compose original music..."),
            ("Simon Willison", "llm-anthropic 0.32")]
    w = 1000
    out = text(34, 62, "What’s happening", 36, TEXT, 800) + text(966, 62, "python3 radar.py", 24, BLUE, 400, "end") + rule(92, w)
    for i, (source, title) in enumerate(rows):
        y = 92 + i * 96
        out += text(34, y + 34, source, 22, DIM) + text(34, y + 74, title, 29, TEXT, 700) + rule(y + 96, w)
    out += text(34, 92 + 5 * 96 + 42, "Five of the top ten from a real run, 25 December 2026. Shortened.", 22, DIM)
    return svg(w, 92 + 5 * 96 + 66, "A real radar run. Five of the headlines, from Claude's blog, Latent Space, the Claude changelog, "
               "Hacker News and Simon Willison.", out)


def main():
    for name, draw in (("logo", logo), ("hero", hero), ("demo", demo), ("loop", loop), ("radar", radar)):
        (HERE / (name + ".svg")).write_text(draw(), encoding="utf-8")
        print("wrote", name + ".svg")


if __name__ == "__main__":
    main()
