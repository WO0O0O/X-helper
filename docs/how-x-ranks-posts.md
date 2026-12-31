# How X ranks a post

Read on 29 December 2026 from X's public code, [xai-org/x-algorithm](https://github.com/xai-org/x-algorithm), at commit `303c941`. Only the parts that decide reach were read. The settings change often, and the code does not show how much any one thing adds to your followers. The prompts and spam thresholds are hidden.

## The path

1. **Collect** recent posts from people you follow, plus posts from strangers that match what you engage with.
2. **Filter.** Posts over 48 hours old drop out, as do replies and reposts by strangers.
3. **Predict** the chance that this viewer will like, reply, share, mute and so on.
4. **Score** each chance times a weight.
5. **Adjust.** Strangers count x0.75. Your second post in one feed counts x0.63, your third x0.44. One small-account post gets a lift.
6. **Remove** duplicates and anything labelled as spam.

## Weights

| Viewer action | Weight |
|---|---|
| Post a video (switched on 15 December, unexplained) | 25 |
| Copy the link | 20 |
| Reply, if you follow each other | 20 |
| Quote | 7 |
| Reply, or send by DM | 5 |
| Follow you | 4 |
| Repost | 1 |
| Like | 0.7 |
| Block, mute, "not interested", report | -31, -59, -62, -234 |

These multiply a predicted chance for one viewer, never a count. Likes are far more common than copied links, so a small weight can still matter most.

## What matters for a small account

- **The lift:** an original post or quote, under 2 hours old, under 200 home views, from 50,000 followers or fewer. A better like rate wins the slot more often, so early silence hurts.
- **The first like** matters: the main pool for strangers is built from posts with at least one.
- **Followers who follow you back** count far more on the reply part of your posts.
- **Reply bait** can be labelled, and then earns no credit for replies.
- **Pasted or mass replies:** the model that scores replies is told whether a reply was pasted and how many you sent in 24 hours. A reply scored 0 is marked as spam.
- **Copy-paste text** across posts or replies can be dropped from search.
- **A quote competes with its original** if a viewer could be shown both.

## Common claims

| Claim | What the code shows |
|---|---|
| Links kill reach | No link penalty in live scoring |
| Premium boosts posts | No direct boost found in post scoring. Verification is an input to reply scoring, size unknown |
| Hashtags help | No hashtag term |
| Like groups help | A code comment says engagement counts for recommendations only if the post was served in the home feed |
