# X-helper

A Claude Code skill and two small scripts that help you run your own X account. They find news, check facts, suggest replies and count what worked. **You write the final words and press Post.**

It never posts, replies, likes, follows or logs in. There are no API keys, no browser cookies and nothing to install beyond Python 3 and Claude Code.

## Start

```bash
git clone https://github.com/WO0O0O/X-helper.git
cd X-helper
cp -r template me
```

Fill in `me/about.md` and `me/voice.md`. Ten minutes is enough. Then open Claude Code in the folder and type `/x-desk`.

`me/` is ignored by git, so your drafts and numbers are never committed. Claude Code does send the files it reads to Anthropic, as with any project, so keep real secrets out of `me/`.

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

## Three habits that matter

1. **Add your opinion when you paste a post**, even three words. No opinion in, bland reply out.
2. **Log your final words every time.** That is how it learns to sound like you.
3. **Ask it to run tests, not give opinions.** Your own result is the one thing nobody else can post.

## The two scripts

Both use only Python's standard library, and both run without Claude.

```bash
python3 radar.py --dry-run        # look at the news, remember nothing
python3 radar.py                  # save a page in radar/ and don't repeat those stories
python3 review.py                 # this week against your normal
python3 -m unittest               # run the tests, no network
```

- **Radar** reads public feeds from Anthropic, OpenAI, Hacker News and others. Change the list in `sources.json`.
- **Review** compares each post with your middle post from the last 20. It won't name a normal before 10 posts, or call a test before 8 posts a side.

## Limits

- It can't see X. You paste the posts.
- The order of the news is a simple word score, so skim the rest.
- It's new, built for one person's account. There are no growth results to show yet.
- Tested on a Mac with Python 3.14.

## Why it doesn't post for you

X [restricts automated posting, liking and replying](https://help.x.com/en/rules-and-policies/x-automation). Mostly, though, people follow people.

MIT licence.
