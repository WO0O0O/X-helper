<p align="center">
<img src="assets/hero.svg" width="100%" alt="Made-up example in the style of an X timeline: a post, and your reply under it. X-helper suggests, you reword it and you press Reply.">
</p>

<p align="center">
<a href="https://github.com/WO0O0O/X-helper/actions/workflows/tests.yml"><img src="https://github.com/WO0O0O/X-helper/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
<img src="https://img.shields.io/badge/Claude%20Code-skill-1D9BF0?style=flat-square" alt="Claude Code skill">
<img src="https://img.shields.io/badge/dependencies-0-1D9BF0?style=flat-square" alt="No dependencies">
<a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-1D9BF0?style=flat-square" alt="MIT licence"></a>
</p>

<p align="center">
<a href="#start-in-two-minutes"><b>Start</b></a> ·
<a href="#what-you-can-type">Commands</a> ·
<a href="#the-two-scripts">Scripts</a> ·
<a href="#what-it-wont-do">Limits</a>
</p>

X-helper finds news, checks facts, suggests replies and counts what worked. You write the final words and press Post. It never logs in to X, so it needs no API key, password or cookies.

<img src="assets/demo.svg" width="100%" alt="Example. You paste a post saying just run 20 agents in parallel, and your view: lol no. X-helper says reply, and offers your own result, a question and a joke. You pick the question, reword it and send it yourself.">

## Start in two minutes

You need Python 3 and [Claude Code](https://code.claude.com/docs/en/setup).

```bash
git clone https://github.com/WO0O0O/X-helper.git
cd X-helper
cp -r template me
claude
```

Then type:

```
/x-desk reply
```

Paste a post you'd like to answer, and add what you really think of it. Fill in `me/about.md` and `me/voice.md` when you have ten minutes. That's when it starts to sound like you.

> [!IMPORTANT]
> Git ignores `me/`, so your drafts and numbers are never committed. Claude Code does send the files it reads to Anthropic, as with any project, so keep real secrets out of `me/`.

## Who does what

<img src="assets/loop.svg" width="100%" alt="Claude finds news, you pick. Claude digs out the facts, you write. Claude checks, you post. Claude counts what worked.">

## What you can type

| Type | You get |
|---|---|
| `/x-desk reply` + pasted posts | Reply, quote or skip for each, then 3 short options to edit |
| `/x-desk radar` | What's new in 12 free sources, and the 3 best to react to |
| `/x-desk read` + a link | 3 useful points, what's new, what's doubtful |
| `/x-desk draft` + an idea | The facts and 3 openings. You write the post |
| `/x-desk check` + your post | POST or FIX: facts, credit, private details, hype |
| `/x-desk log` + the link and your words | A record that teaches it your voice |
| `/x-desk review` | This week's posts against your normal, and what to try next |

**Three habits make it much better**

1. **Add your opinion when you paste a post**, even three words. No opinion in, bland reply out.
2. **Log your final words every time.** That is how it learns to sound like you.
3. **Ask it to run tests, not give opinions.** Nobody else can post your result.

## Guides

Readable without installing anything.

| Guide | What's in it |
|---|---|
| [How X ranks a post](docs/how-x-ranks-posts.md) | X's public code: the path, the weights, common claims checked |
| [Growing a small account](docs/growing.md) | Reply habits and post shapes to test |
| [Knowing what worked](docs/measuring.md) | What to log, and why small tests mislead |

## The two scripts

They also work without Claude, and use only Python's standard library.

### Radar: what's new

<img src="assets/radar.svg" width="100%" alt="Five headlines from a real radar run, from Claude's developer blog, Latent Space, the Claude changelog, Hacker News and Simon Willison.">

```bash
python3 radar.py --dry-run    # look, and remember nothing
python3 radar.py              # save a page in radar/, and don't repeat those stories
```

It reads public feeds from Anthropic, OpenAI, Hacker News and others. Change the list in [`sources.json`](sources.json).

### Review: what worked

<img src="assets/chart.svg" width="100%" alt="Example chart with made-up numbers: 20 posts, a middle post of 124 views, and two blue bars at 1,310 and 860 views.">

```bash
python3 review.py                          # this week against your normal
python3 review.py --chart me/chart.svg     # and draw the picture
```

Your normal is the middle post of your last 20, so one lucky hit doesn't fool you. It won't call anything a hit before you have 10 posts, or compare two styles before each has 8. The chart above uses [made-up numbers](assets/example-posts.csv).

## What it won't do

- **Post, reply, like, follow or log in.** X [restricts automating these](https://help.x.com/en/rules-and-policies/x-automation). Mostly, though, people follow people.
- **See X.** You paste the posts.
- **Promise growth.** It's new and built for one person's account, so there are no results to show yet.
- **Rank news perfectly.** The order is a simple word score, so skim the rest.

<details>
<summary><b>What's in here</b></summary>

| Path | What it is |
|---|---|
| [`.claude/skills/x-desk/`](.claude/skills/x-desk/SKILL.md) | The skill: every mode and its limits |
| [`radar.py`](radar.py), [`review.py`](review.py) | The two scripts |
| [`docs/`](docs/) | The three guides |
| [`template/`](template/) | Blank files to copy into `me/` |
| [`assets/make.py`](assets/make.py) | Draws every picture here except the chart, which `review.py` draws |
| `test_radar.py`, `test_review.py` | Run with `python3 -m unittest`. No network needed |

</details>

## Licence

MIT. X-helper is an independent project, not affiliated with X or Anthropic.
