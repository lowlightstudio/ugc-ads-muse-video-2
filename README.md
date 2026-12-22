# UGC ads with Muse Video 2

A prompt skill for Claude Code that makes UGC-style ad clips (a creator talking to the lens in a real room) with Meta's Muse Video 2 (APIMart model `muse-video-2-ext`). The creator photo comes from a realistic phone-photo base plus a precise edit (Muse Image 2 is only a quick test option).

It gives Claude twelve UGC formats (bathroom mirror, parked car, kitchen unboxing, desk review, walk and talk, couch, gym locker, vanity, porch package, shower shelf, office break, park bench), a two-step flow (the creator photo as a neutral base plus a precise retouch, then the clip that starts from it), three opening lines, a linter that knows what makes a take sound like an ad, the cost, generate commands for your own APIMart account, and a table of fixes.

## Install

```
bash install.sh
```

Needs Python 3.9 or newer. `ffmpeg` is optional (used to check a finished clip).

## Use

In Claude Code, ask: *"make a UGC ad with Muse Video 2 for an amber dropper bottle, bathroom mirror"*.

You can also run the engine yourself:

```
python3 scripts/ugc.py formats
python3 scripts/ugc.py hooks --product "a ceramic mug" --pain "cold coffee"
python3 scripts/ugc.py creator --format mirror-morning --out creator.txt
# creator.txt = neutral base prompt, creator-retouch.txt = retouch prompt; make the photo with a realistic portrait model + a precise edit, then save it as creator.png
python3 scripts/ugc.py ad --format mirror-morning --product "an amber glass dropper bottle with no label" --line "Okay, I need to talk about this." --out ad.txt
python3 scripts/ugc.py check ad.txt --seconds 8
python3 scripts/ugc.py generate clip.mp4 --seconds 8 --prompt-file ad.txt --image creator.png
```

`photo` (a quick test only, not for the final) and `generate` are dry runs until you add `--yes`. To really generate, put your own APIMart key in the shell (`export APIMART_API_KEY=...`). Nothing is stored and nothing is sent anywhere except to APIMart when you say yes.

See the whole flow offline with nothing spent: `python3 scripts/ugc.py example`. Test the skill on your machine: `python3 scripts/selftest.py`.

A clip costs $0.012 per second at 720p (8 s is $0.10) and a still $0.01. Check your APIMart dashboard: prices can change.

A fair warning: an AI person cannot honestly say they use a real brand. Read `references/method.md`, "The honest part".

Made by LOWLIGHT STUDIO. MIT licence.
