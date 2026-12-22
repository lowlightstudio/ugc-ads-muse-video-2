---
name: ugc-ads-muse-video-2
description: "Makes UGC-style ad clips with Meta's Muse Video 2 (APIMart muse-video-2-ext) (creator photo from a realistic phone-photo base plus a precise edit): a creator talking to the lens in a real place, starting mid-sentence, with one exact spoken line of about 8 s. Builds the neutral creator photo prompt and its retouch prompt, the clip prompt in frame mode, three opening lines, lints for what makes it sound like an ad, gives the real cost and runs it on the user's own APIMart account. Use it when someone says \"make a UGC ad with Muse Video 2\", \"UGC ad\", \"creator video for my product\", \"selfie style product video\", \"testimonial style clip\", \"talking head ad\", \"TikTok style ad with an AI creator\", or needs to fix a take that sounds like an ad, has plastic skin, or invents letters on the pack. Not for Muse Video 1, cinematic ads, or other video models."
---

# UGC ads with Muse Video 2

Turn a product and one spoken line into a UGC-style clip: first a photo of the creator (a realistic phone-photo base, retouched with a precise edit), then an 8 s clip that starts from that photo (Muse Video 2, frame mode). Then lint it, optionally generate it on the user's own APIMart account, and check the take.

What this adds over a plain prompt: twelve formats built from real places and the light that is really there, a linter for the UGC failure modes (sounds like an ad, line too fast, polish words, no mid-action start, brands and testimonials), exact cost, and a table of fixes. It is a prompt skill: everything it knows is in `references/` and `library/`.

## Models (read first)
Clip: `muse-video-2-ext` at APIMart (4 to 30 s, 720p, sound always on). Creator photo: NOT Muse Image 2 for the final (see step 4); `muse-image-2-ext` is only a cheap test. If a source talks about clips of 2 to 10 s or `muse-video-ext`, it is Muse Video 1: discard it. APIMart does not offer reference audio, editing or extending. Details: `references/engine.md`.

## Install
```
bash install.sh
```
Python 3.9 or newer, nothing else needed. `ffmpeg` is optional (it checks a finished clip). To generate, put the key in the shell: `export APIMART_API_KEY=...` (never write it in a file).

## How to run it
When the user asks for a UGC ad, Claude does this, in order:

1. **Gate and honesty.** What is the product? Is it a real brand? An AI person cannot say they use a real brand. For a demo, keep the product unbranded. For a real brand's ad: label it as an ad, keep claims true of the product. Read `references/method.md`, "The honest part", if in doubt.
2. **Pick the format:** `python3 scripts/ugc.py formats`. Choose by `best_for`; say which one and why in one line.
3. **Pick the line.** `python3 scripts/ugc.py hooks --product "..." --pain "..."` gives three openings (frustration, direct opinion, already mid-action). Keep the user's own words if they gave a line. About 20 words at most for 8 s, no results or numbers that are not true.
4. **The creator photo, in two steps:** `python3 scripts/ugc.py creator --format ID --product "..." --out creator.txt` writes a NEUTRAL base prompt (invented person, pose, UGC framing, place, product; no light, colour, camera or era) and `creator-retouch.txt`. (a) Make the BASE with a realistic phone-photo portrait model (for example Soul by Higgsfield): try several presets or styles with the same seed and keep the most believable. (b) Retouch it with an image editor (for example GPT Image) using `creator-retouch.txt`: only clean the product (no letters, no logos) and what is wrong, complexity low, with the phrase "keep Image 1's photographic texture, lens softness, depth of field, natural contrast and colour exactly"; never the words "photorealistic", "sharp", "vivid" or "hyper-detailed". OPEN the result and look: real skin, plain pack, product held well. `ugc.py photo` (Muse Image 2) is a quick cheap TEST only: as the first frame it makes the video look AI-generated.
5. **The clip prompt:** `python3 scripts/ugc.py ad --format ID --product "..." --line "exact line" --out ad.txt`. It prints its own lint.
6. **Lint:** `python3 scripts/ugc.py check ad.txt --seconds 8`. SERIOUS means fix first. Read the warnings and fix those that apply. If the phone itself is the product, the phone warning is expected.
7. **Say the cost and wait for a yes:** `python3 scripts/ugc.py cost --seconds 8` (the clip is $0.10; the creator photo is made with your photo tools, so its cost is theirs; `--image 1` adds a $0.01 Muse Image test still). Retakes cost the same again: judge a prompt over several takes.
8. **Generate:** `python3 scripts/ugc.py generate clip.mp4 --seconds 8 --prompt-file ad.txt --image creator.png`. Dry run until `--yes`: show it first, then repeat with `--yes`. A clip or photo still rendering: `python3 scripts/ugc.py status TASK_ID --out clip.mp4` (add `--kind image` for a still).
9. **Check the take:** `python3 scripts/ugc.py verify clip.mp4` makes a contact sheet and an audio file. Look at the sheet, transcribe the audio (any speech-to-text), compare the words with the line. Do not call a take good without both.
10. **Fix, one change at a time:** find the symptom in `references/fixes.md`, change ONE thing, retake once.
11. **Deliver** in the format below. Nothing is published or sent anywhere.

To see the whole flow with nothing spent and no key: `python3 scripts/ugc.py example`. To check the skill works on this machine: `python3 scripts/selftest.py`.

## How to judge the result
- It looks filmed by the creator herself: handheld sway, a real room, a window a little too bright, skin with pores and a shine. Not a studio.
- It starts talking in the first half second. No silent smile.
- The line comes out word for word, once, and the mouth stops when it ends. About 2.5 words per second or less.
- Same face, outfit and room in every frame of the contact sheet.
- The product keeps its shape, comes to the lens around second 3, and its pack has no invented letters.
- No music, no on-screen text. If any appears, use the row of `references/fixes.md` with that symptom.
- Two failures of the same kind: change the approach (another format or a new photo), do not insist.
- If it is for a real brand, it is labelled as an ad and every claim is true of the product.

## Delivery format
1. One line if something matters (a real brand, a testimonial claim, a content-safety risk).
2. Format chosen and why, in one line.
3. The neutral base prompt, the retouch prompt, then the clip prompt, each in one English code block.
4. Settings: creator photo from a realistic phone-photo base plus a precise edit, 9:16. Clip `muse-video-2-ext`, mode `frame` (the photo is the only image), `duration`, `resolution: 720p`, `aspect_ratio: 9:16`, sound always on, no seed, no negative prompt. Say the model may change a word, so the take is checked against the line.
5. Cost: `Clip: $0.10 (8 s at 720p), plus whatever your photo tools charge. Launch it?`
6. One short offer of one adjustment (another format, another opening line).

## Files
| Path | What it is |
|---|---|
| `scripts/ugc.py` | the engine: formats, creator (base + retouch prompts), ad, hooks, photo (test only), check, cost, generate, status, verify, example |
| `scripts/selftest.py` | offline test of every command: `python3 scripts/selftest.py` |
| `library/formats.json` | twelve UGC formats: place, framing, light, camera, product action, acting, sound, wardrobe |
| `references/method.md` | the UGC method and the honest part about brands and testimonials |
| `references/engine.md` | what Muse Video 2 accepts at APIMart, price, strengths and limits |
| `references/fixes.md` | symptom, cause and the one change, UGC rows first |
| `references/sources.md` | where each fact comes from and how sure it is |
| `skill.json` | name, version and the phrase that triggers the skill |
| `install.sh` | copies the skill to `~/.claude/skills` and runs the self test |
