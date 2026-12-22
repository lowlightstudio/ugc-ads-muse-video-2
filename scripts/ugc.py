#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 LOWLIGHT STUDIO
"""
ugc.py: the engine of the UGC ads with Muse Video 2 prompt skill. Standard library only.

  python3 scripts/ugc.py formats                                              # the 12 UGC formats
  python3 scripts/ugc.py hooks --product "a ceramic mug" --pain "cold coffee"   # three opening lines
  python3 scripts/ugc.py creator --format mirror-morning --out creator.txt      # neutral base prompt + retouch prompt for the creator photo
  python3 scripts/ugc.py photo creator.png --prompt-file creator.txt            # quick cheap TEST photo only (dry run until --yes)
  python3 scripts/ugc.py ad --format mirror-morning --product "..." --line "..." --out ad.txt   # prompt for the clip (Muse Video 2)
  python3 scripts/ugc.py check ad.txt --seconds 8                               # lint plus UGC checks, before you spend
  python3 scripts/ugc.py cost --seconds 8 --image 1                             # what it costs
  python3 scripts/ugc.py generate out.mp4 --seconds 8 --prompt-file ad.txt --image creator.png
  python3 scripts/ugc.py status TASK_ID --out out.mp4                           # pick up a clip still rendering
  python3 scripts/ugc.py verify out.mp4                                         # contact sheet + audio, to check the take
  python3 scripts/ugc.py example                                                # the whole flow, offline, nothing spent

Generation uses your own APIMart account: set APIMART_API_KEY in your shell (never in a file you share).
`photo` and `generate` are dry runs until you add --yes, so nothing is spent by accident.
Prices used: video $0.012 per second at 720p, still $0.01 each (check your APIMart dashboard: prices can change).
Note on `check`: it warns when the prompt names a phone. When the phone IS the product, that warning is expected.
"""
import argparse, base64, json, mimetypes, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
LIBRARY = os.path.join(SKILL, "library")
API = "https://api.apimart.ai/v1"
MODEL = "muse-video-2-ext"
IMAGE_MODEL = "muse-image-2-ext"
MILLS_PER_SECOND = 12          # 0.012 dollars per second, kept in thousandths of a dollar to avoid float rounding
IMAGE_CENTS = 1                # one still costs $0.01
RATIOS = ["1:1", "16:9", "9:16", "4:3", "3:4", "3:2", "2:3", "21:9", "auto"]
LONG_DASHES = ("\u2014", "\u2013")
DEFAULT_PRODUCT = "an amber glass dropper bottle with no label"
BRANDS = ["Apple", "AirPods", "Nike", "Samsung", "Sony", "Dyson", "Starbucks", "Nespresso", "L'Oreal", "The Ordinary",
          "Sephora", "Coca-Cola", "Adidas", "Amazon", "Google", "Pepsi", "McDonald", "IKEA", "Gymshark", "Rhode", "CeraVe"]
TESTIMONIAL = ["three weeks in", "changed my life", "i've been using", "i have been using", "my skin has never", "i lost"]
POLISH = ["studio lighting", "commercial", "cinematic", "professional lighting", "perfect skin", "flawless", "advertisement"]


class UserError(Exception):
    pass


def cost_cents(seconds):
    """Rounded UP to the next cent."""
    return -(-seconds * MILLS_PER_SECOND // 10)


def money(cents):
    return "$%d.%02d" % (cents // 100, cents % 100)


# ---------------------------------------------------------------- check
def lint(text, seconds, mode, images):
    """Returns (serious, warnings). Serious ones would waste the clip or be rejected."""
    low = text.lower()
    serious, warn = [], []
    if not 4 <= seconds <= 30:
        serious.append("duration must be 4 to 30 seconds")
    if mode == "frame" and images != 1:
        serious.append("mode frame needs EXACTLY 1 image (it becomes the first frame)")
    if mode == "reference" and not 1 <= images <= 10:
        serious.append("mode reference takes 1 to 10 images")
    if mode == "text" and images:
        serious.append("text mode takes no images")
    if not text.strip():
        serious.append("the prompt is empty")
    if len(text) > 32000:
        serious.append("prompt is longer than 32,000 characters")
    if any(d in text for d in LONG_DASHES):
        warn.append("long dash in the prompt: use a comma, a colon or a full stop (it can end up read aloud or rendered)")
    # timed shots must fit the clip and run forward
    spans = [(float(a), float(b)) for a, b in re.findall(r"\[\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*s\s*\]", text)]
    prev_end = 0.0
    for a, b in spans:
        if b <= a:
            serious.append("a timed shot ends before it starts: [%g-%gs]" % (a, b))
        if b > seconds + 0.01:
            serious.append("a timed shot runs to %gs but the clip is %ds" % (b, seconds))
        if a + 0.01 < prev_end:
            warn.append("timed shots overlap or go backwards near [%g-%gs]" % (a, b))
        prev_end = max(prev_end, b)
    if len(spans) > 16:
        warn.append("%d timed shots: more than about 16 per clip and the model starts skipping some" % len(spans))
    if seconds > 13 and len(spans) > 6:
        warn.append("clips over 13 s with a dense shot list skip shots: split into clips of about 10 s")
    # sound and text
    if "no music" not in low:
        warn.append("no 'No music' line: the model may add music (and the word 'trailer' always does)")
    quoted = re.findall(r'["\u201c]([^"\u201d]+)["\u201d]', text)
    if "no speech" not in low and not quoted:
        warn.append("no dialogue and no 'No speech': people in the shot may start talking on their own")
    if "no on-screen text" not in low and "no text" not in low and "reads exactly" not in low:
        warn.append("no 'No on-screen text' line: stray lettering may appear")
    for line in quoted:
        n = len(line.split())
        if n > 3 * seconds:
            warn.append("a line of %d words in %d s: too fast, keep to about 3 words per second" % (n, seconds))
    if seconds > 12 and quoted:
        warn.append("dialogue in a clip over 12 s: check the second half carefully")
    if len(quoted) > 1 and "exactly once" not in low and "once" not in low:
        warn.append("several lines: say each line is spoken once, and name who speaks it")
    if seconds >= 20 and "no cuts" not in low and "hard cut" not in low:
        warn.append("20 s or more can add a cut nobody asked for: write 'one continuous shot, no cuts' or declare the cuts")
    # words that hurt
    for w in ("cinematic", "8k", "masterpiece", "film grain", "50mm", "4k", "ultra realistic"):
        if w in low:
            warn.append("'%s' is an empty quality label and tends to give a plastic look: describe real light and materials" % w)
    if re.search(r"\b(smartphone|phone|phone-style)\b", low):
        warn.append("naming a phone or smartphone makes the model draw phones and screens in the scene: describe the framing, not the recording device")
    if re.search(r"\btrailer\b", low):
        warn.append("'trailer' brings music")
    if re.search(r"\b(add a title|in post|later add|we will add|to be added|edit later|cut here)\b", low):
        warn.append("production notes get rendered into the video: describe only what is seen and heard")
    if re.search(r"\b(do not|don't|without|avoid)\b", low):
        warn.append("negative phrasing found: naming what you do not want can make it appear (say what you want instead).")
    if "preserve 100%" in low:
        warn.append("'preserve 100%' tends to return the clip unchanged")
    if mode == "reference" and "@image" not in low:
        warn.append("reference mode without @Image1 tags: say what each image is for (face, place, outfit)")
    if mode == "frame" and "@image" in low:
        warn.append("frame mode has no @ tags: the photo IS the first frame; describe it as 'exactly as in the first frame'")
    return serious, warn


def http(method, url, key, body=None, extra=None):
    h = {"Authorization": "Bearer " + key, "Accept": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    h.update(extra or {})
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        return json.load(urllib.request.urlopen(req, timeout=90))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode()[:300]
        except Exception:
            pass
        raise UserError("APIMart answered %s. %s" % (e.code, detail or "Check your key and balance."))
    except (urllib.error.URLError, TimeoutError) as e:
        raise UserError("Could not reach APIMart (%s). The clip may still be rendering: do not resend, use `status` with the task id." % e)


def build_body(prompt, seconds, ratio, mode, image_paths):
    body = {"model": MODEL, "prompt": prompt, "duration": seconds, "resolution": "720p", "aspect_ratio": ratio}
    if image_paths:
        urls, total = [], 0
        for p in image_paths:
            if not os.path.isfile(p):
                raise UserError("Image not found: " + p)
            raw = open(p, "rb").read()
            total += len(raw)
            mt = mimetypes.guess_type(p)[0] or "image/png"
            if mt not in ("image/png", "image/jpeg", "image/webp"):
                raise UserError("Images must be PNG, JPEG or WebP: " + p)
            urls.append("data:%s;base64,%s" % (mt, base64.b64encode(raw).decode()))
        if total > 11 * 1024 * 1024:
            raise UserError("The images add up to more than 11 MiB. Shrink them (JPEG at about 2000 px is plenty).")
        body["image_urls"] = urls
        body["generation_type"] = "frame" if mode == "frame" else "reference"
    return body


def image_urls(paths):
    urls, total = [], 0
    for p in paths:
        if not os.path.isfile(p):
            raise UserError("Image not found: " + p)
        raw = open(p, "rb").read()
        total += len(raw)
        mt = mimetypes.guess_type(p)[0] or "image/png"
        if mt not in ("image/png", "image/jpeg", "image/webp"):
            raise UserError("Images must be PNG, JPEG or WebP: " + p)
        urls.append("data:%s;base64,%s" % (mt, base64.b64encode(raw).decode()))
    if total > 11 * 1024 * 1024:
        raise UserError("The images add up to more than 11 MiB. Shrink them (JPEG at about 2000 px is plenty).")
    return urls


def build_image_body(prompt, ratio, resolution, refs):
    body = {"model": IMAGE_MODEL, "prompt": prompt, "size": ratio, "resolution": resolution, "n": 1}
    if refs:
        body["image_urls"] = image_urls(refs)
    return body


# ---------------------------------------------------------------- UGC checks
def ugc_lint(text, seconds, mode, images):
    """Muse lint plus the warnings that matter for a UGC ad. Returns (serious, warnings)."""
    serious, warn = lint(text, seconds, mode, images)
    low = text.lower()
    for line in re.findall(r'["\u201c]([^"\u201d]+)["\u201d]', text):
        n = len(line.split())
        if seconds and n / float(seconds) > 2.5:
            warn.append("the line has %d words in %d s (%.1f per second): a creator talks at about 2.5 or less, or the take sounds rushed and the model changes words" % (n, seconds, n / float(seconds)))
    for w in POLISH:
        if w in low:
            warn.append("'%s' makes it look like a produced ad: UGC looks like someone filmed it in a real room with the light that was there" % w)
    if not re.search(r"already|mid-sentence|mid-action|\bmid-", low):
        warn.append("no mid-action start: UGC begins already speaking, in the first half second. Write 'already speaking, mid-sentence'")
    for b in BRANDS:
        if re.search(r"(?<![A-Za-z])" + re.escape(b.lower()) + r"(?![A-Za-z])", low):
            warn.append("the brand '%s' is named: an AI person cannot honestly say they use a real brand. Keep the product unbranded for a demo, or make it a labelled ad with claims that are true" % b)
    for t in TESTIMONIAL:
        if t in low:
            warn.append("testimonial claim ('%s'): a made-up person giving a testimonial is fine for a demo without a brand, never for a real brand's ad (label it as an ad and keep every claim true to the product)" % t)
    return serious, warn


def cmd_check(a):
    text = open(a.file, encoding="utf-8").read() if a.file != "-" else sys.stdin.read()
    serious, warn = ugc_lint(text, a.seconds, a.mode, a.images)
    print("words: %d | %d s | mode %s | cost %s (%s per second at 720p)" % (
        len(text.split()), a.seconds, a.mode, money(cost_cents(a.seconds)), "$0.012"))
    for s in serious:
        print("SERIOUS:", s)
    for w in warn:
        print("WARNING:", w)
    print("OK" if not serious else "FIX FIRST")
    return 1 if serious else 0


# ---------------------------------------------------------------- formats
def load_formats():
    path = os.path.join(LIBRARY, "formats.json")
    try:
        return json.load(open(path, encoding="utf-8"))["formats"]
    except (OSError, ValueError, KeyError):
        raise UserError("The format library is missing or damaged: " + path)


def find_format(fid):
    for f in load_formats():
        if f["id"] == fid:
            return f
    raise UserError("No format called '%s'. Run: python3 scripts/ugc.py formats" % fid)


def cmd_formats(a):
    for f in load_formats():
        print("%-22s %2d s  %s" % (f["id"], f["seconds"], f["title"]))
        print("%-22s best for: %s" % ("", f["best_for"]))
    return 0


def person(f):
    """He or she, taken from how the format is written."""
    blob = " ".join(f.get(k, "") for k in ("camera", "product_action", "acting"))
    if re.search(r"\bhe\b", blob):
        return {"man": True, "he": "he", "his": "his", "who": "a man of about 28",
                "voice": "a man in his late twenties, a relaxed neutral English accent, an easy conversational pace, casual, like telling a friend"}
    return {"man": False, "he": "she", "his": "her", "who": "a woman of about 22",
            "voice": "a woman in her early twenties, a relaxed neutral English accent, an easy conversational pace, casual, like telling a friend"}


def write_or_print(text, out):
    if out:
        open(out, "w", encoding="utf-8").write(text + "\n")
        print("wrote", out)
    else:
        print(text)


# ---------------------------------------------------------------- creator (still)
# Words that belong to the photo preset or to the video prompt, never to the NEUTRAL base prompt.
NEUTRAL_BANNED = r"light|lighting|lamp|bulb|glow|neon|daylight|sun|golden|warm|cool|camera|lens|grain|film|35\s?mm|vintage|retro|cinematic|photorealistic|sharp|vivid|hyper|morning|evening|night|afternoon|dusk|dawn"
SCRUB = [
    (r"\s+in the (morning|evening)", ""), (r"\s+at night", ""), (r"\s+in late afternoon", ""),
    (r"front-camera ", ""), (r"propped camera framing", "propped framing"),
    (r"towards the lens", "towards the viewer"),
    (r", a warm desk lamp", ""), (r", a TV glow off frame", ""),
    (r"a ring light switched off", "a ring stand"), (r"fairy lights", "string decorations"),
]


def neutral(text):
    for pat, rep in SCRUB:
        text = re.sub(pat, rep, text)
    return text


def retouch_prompt(product):
    return (
        "Precise photo edit of Image 1. Make the product in the hand %s with a clean plain surface: no letters, no logos, no text anywhere on it. "
        "Fix only that, and anything else that looks wrong in the hands or the pack. Keep Image 1's photographic texture, lens softness, "
        "depth of field, natural contrast and colour exactly. Change nothing else. Complexity low." % product)


def cmd_creator(a):
    f = find_format(a.format)
    p = person(f)
    who = a.who or p["who"]
    product = a.product or DEFAULT_PRODUCT
    text = (
        "A candid selfie-style photo of %s, an invented person. Framing: %s. "
        "Place: %s. "
        "%s wears %s. Nothing %s wears has a logo or lettering. "
        "%s holds %s in one hand at chest height, the pack plain, with no label, no logo and no lettering on it. "
        "%s mouth is slightly open as if in the middle of a sentence, eyes towards the viewer, a natural unposed expression. "
        "Vertical 9:16. No other text anywhere in the image."
    ) % (who, f["framing"], f["place"], p["he"].capitalize(), f["wardrobe"], p["he"],
         p["he"].capitalize(), product, p["his"].capitalize())
    text = neutral(text)
    retouch = retouch_prompt(product)
    write_or_print(text, a.out)
    rpath = None
    if a.out:
        rpath = os.path.splitext(a.out)[0] + "-retouch.txt"
        open(rpath, "w", encoding="utf-8").write(retouch + "\n")
        print("wrote", rpath)
    else:
        print("\nRetouch prompt (step b):\n" + retouch)
    print("This is step (a), the NEUTRAL base prompt: no light, colour, camera or era on purpose. The style preset of a realistic portrait model gives those.")
    print("Step (a): make the base with a realistic phone-photo portrait model (for example Soul by Higgsfield). Try several presets or styles with the SAME seed and keep the most believable one.")
    print("Step (b): precise edit of that photo with an image editor (for example GPT Image) using the retouch prompt, complexity low, only to clean the product and what is wrong.")
    print("Then use the retouched photo as the only image of the clip: python3 scripts/ugc.py generate clip.mp4 --seconds 8 --prompt-file ad.txt --image creator.png")
    print("(`photo` still exists as a quick cheap TEST only: a Muse Image photo as first frame makes the video look AI-generated.)")
    return 0


# ---------------------------------------------------------------- ad (video prompt)
def cmd_ad(a):
    f = find_format(a.format)
    if not a.line.strip():
        raise UserError("Give the exact spoken line with --line \"...\"")
    if '"' in a.line:
        raise UserError("Leave double quotes out of the line: the prompt puts the line in double quotes by itself.")
    if not 4 <= a.seconds <= 30:
        raise UserError("Muse Video 2 makes clips of 4 to 30 seconds.")
    p = person(f)
    product = a.product or DEFAULT_PRODUCT
    voice = a.voice or p["voice"]
    t = max(2, int(round(a.seconds * 0.4)))
    he, his = p["he"], p["his"]
    text = (
        "The same person, place and light exactly as in the first frame. "
        "One continuous shot of %d seconds, no cuts. "
        "Camera: %s. Framing: %s. "
        "Place: %s. Light: %s. "
        "%s speaking in the first half second, in the middle of a sentence, eyes on the lens. Acting: %s. "
        "At about second %d, %s: the product, %s, comes towards the lens and stays readable. "
        "%s says exactly this, once, and %s mouth stops when the line ends: \"%s\" "
        "Voice: %s. "
        "Sound: %s. No music, no on-screen text. "
        "Locks: same face, same hair, same outfit (%s), same room and light in every frame; "
        "the product keeps its shape, its size and its plain blank surface from start to end."
    ) % (a.seconds, f["camera"], f["framing"], f["place"], f["light"],
         he.capitalize() + " is already", f["acting"],
         t, f["product_action"], product, he.capitalize(), his, a.line.strip(),
         voice, f["sound"], f["wardrobe"])
    write_or_print(text, a.out)
    serious, warn = ugc_lint(text, a.seconds, "frame", 1)
    for s in serious:
        print("SERIOUS:", s)
    for w in warn:
        print("WARNING:", w)
    print("Lint: %s | send with mode frame and the creator photo as the only image | cost %s" % (
        "FIX FIRST" if serious else "OK", money(cost_cents(a.seconds) + IMAGE_CENTS)))
    return 1 if serious else 0


# ---------------------------------------------------------------- hooks
def cmd_hooks(a):
    product = a.product.strip()
    if not product:
        raise UserError("Say what the product is: --product \"...\"")
    pain = (a.pain or "").strip() or "this one small thing that keeps going wrong"
    lines = [
        ("frustration", "Okay, I need to talk about %s, because it keeps happening and nobody mentions it." % pain),
        ("direct opinion", "Hot take: you do not need ten of these, you need the right one, so here is what I look at first."),
        ("already mid-action", "So I just opened it and, wait, look at this, this is exactly what I wanted to show you."),
    ]
    print("Product: %s" % product)
    for name, line in lines:
        n = len(line.split())
        print("%-19s (%2d words, about %.0f s): %s" % (name, n, n / 2.5 + 0.5, line))
    print("These are openings, not claims. Do not add results, numbers or 'I have been using it' unless they are true of the product.")
    print("Use one as --line in: python3 scripts/ugc.py ad --format <id> --product \"...\" --line \"...\"")
    return 0


# ---------------------------------------------------------------- cost
def cmd_cost(a):
    if not 4 <= a.seconds <= 30:
        raise UserError("Muse Video 2 makes clips of 4 to 30 seconds.")
    video = cost_cents(a.seconds) * a.clips
    stills = IMAGE_CENTS * a.image
    print("%d clip(s) of %d s at 720p: %s ($0.012 per second, rounded up to the cent)" % (a.clips, a.seconds, money(video)))
    if a.image:
        print("%d still(s) with Muse Image 2: %s ($0.01 each)" % (a.image, money(stills)))
    print("Total: %s" % money(video + stills))
    return 0


# ---------------------------------------------------------------- generate / photo / status
def build_body(prompt, seconds, ratio, mode, image_paths):
    body = {"model": MODEL, "prompt": prompt, "duration": seconds, "resolution": "720p", "aspect_ratio": ratio}
    if image_paths:
        body["image_urls"] = image_urls(image_paths)
        body["generation_type"] = "frame" if mode == "frame" else "reference"
    return body


def first_url(value):
    return value[0] if isinstance(value, list) and value else value


def fetch_result(task_id, key, out, kind="videos"):
    for _ in range(180):                        # up to about 24 minutes at 8 s
        s = http("GET", "%s/tasks/%s?language=en" % (API, task_id), key)["data"]
        state = s.get("status")
        if state == "completed":
            try:
                url = first_url(s["result"][kind][0]["url"])
            except (KeyError, IndexError, TypeError):
                raise UserError("The task finished but has no %s in its answer: %s" % (kind, json.dumps(s)[:300]))
            if not isinstance(url, str):
                raise UserError("The task finished but the link is missing: " + json.dumps(s)[:300])
            urllib.request.urlretrieve(url, out)
            return out
        if state == "failed":
            err = (s.get("error") or {})
            msg = err.get("message") if isinstance(err, dict) else str(err)
            raise UserError("The task failed: %s. If it says content policy, rewrite the prompt without famous names, brands or violence and try once more." % (msg or "no reason given"))
        time.sleep(8)
    raise UserError("Still rendering after 24 minutes. Pick it up later: python3 scripts/ugc.py status %s --out %s" % (task_id, out))


def need_key():
    key = os.environ.get("APIMART_API_KEY", "").strip()
    if not key:
        raise UserError("Set your APIMart key first:  export APIMART_API_KEY=...   (get one in your APIMart account; it is never stored by this skill)")
    return key


def read_prompt(a):
    prompt = a.prompt if a.prompt else open(a.prompt_file, encoding="utf-8").read().strip() if a.prompt_file else ""
    if not prompt:
        raise UserError("Give the prompt with --prompt-file file.txt or --prompt \"...\"")
    return prompt


def submit(url, key, body):
    r = http("POST", url, key, body, {"Idempotency-Key": str(uuid.uuid4())})
    try:
        return r["data"][0]["task_id"]
    except (KeyError, IndexError, TypeError):
        raise UserError("APIMart answered, but without a task id: " + json.dumps(r)[:300])


def show_body(body):
    shown = dict(body)
    if "image_urls" in shown:
        shown["image_urls"] = ["<%d image(s), base64>" % len(body["image_urls"])]
    print("Settings:", json.dumps({k: v for k, v in shown.items() if k != "prompt"}, ensure_ascii=False))
    print("Prompt that will be sent:\n" + body["prompt"] + "\n")


def cmd_generate(a):
    prompt = read_prompt(a)
    images = a.image or []
    mode = a.mode or ("frame" if len(images) == 1 else "reference" if images else "text")
    serious, warn = ugc_lint(prompt, a.seconds, mode, len(images))
    if a.ratio not in RATIOS:
        serious.append("ratio must be one of " + ", ".join(RATIOS))
    for s in serious:
        print("SERIOUS:", s)
    for w in warn:
        print("WARNING:", w)
    if serious:
        print("Fix the serious points first. Nothing was sent.")
        return 1
    body = build_body(prompt, a.seconds, a.ratio, mode, images)
    show_body(body)
    print("Cost: %s (%d s at 720p)" % (money(cost_cents(a.seconds)), a.seconds))
    if not a.yes:
        print("Dry run: nothing was sent and nothing was spent. Add --yes to generate.")
        return 0
    key = need_key()
    task = submit(API + "/videos/generations", key, body)
    print("task", task, "(rendering, usually 30 to 90 seconds)", flush=True)
    fetch_result(task, key, a.out, "videos")
    print("done: %s | spent about %s" % (a.out, money(cost_cents(a.seconds))))
    print("Next: python3 scripts/ugc.py verify %s" % a.out)
    return 0


PHOTO_WARNING = "test only: a Muse Image photo as first frame makes the video look AI-generated; use a real-photo base + precise edit for the final"


def cmd_photo(a):
    print("WARNING: " + PHOTO_WARNING)
    prompt = read_prompt(a)
    if a.ratio not in RATIOS:
        raise UserError("ratio must be one of " + ", ".join(RATIOS))
    if a.resolution not in ("1K", "2K", "4K"):
        raise UserError("resolution must be 1K, 2K or 4K")
    if not prompt.strip():
        raise UserError("The prompt is empty.")
    body = build_image_body(prompt, a.ratio, a.resolution, a.image or [])
    show_body(body)
    print("Cost: %s (one still with %s)" % (money(IMAGE_CENTS), IMAGE_MODEL))
    if not a.yes:
        print("Dry run: nothing was sent and nothing was spent. Add --yes to generate.")
        return 0
    key = need_key()
    task = submit(API + "/images/generations", key, body)
    print("task", task, "(rendering)", flush=True)
    fetch_result(task, key, a.out, "images")
    print("done: %s | spent about %s" % (a.out, money(IMAGE_CENTS)))
    print("Look at it: this is a test photo. " + PHOTO_WARNING)
    return 0


def cmd_status(a):
    key = need_key()
    fetch_result(a.task_id, key, a.out, "images" if a.kind == "image" else "videos")
    print("done:", a.out)
    return 0


# ---------------------------------------------------------------- verify
def cmd_verify(a):
    if not os.path.isfile(a.clip):
        raise UserError("File not found: " + a.clip)
    if subprocess.run(["which", "ffmpeg"], capture_output=True).returncode != 0:
        raise UserError("ffmpeg is needed to check a take (macOS: brew install ffmpeg).")
    out = a.out or os.path.splitext(a.clip)[0] + "-check"
    os.makedirs(out, exist_ok=True)
    sheet = os.path.join(out, "frames.png")
    audio = os.path.join(out, "audio.wav")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.clip, "-vf", "fps=1,scale=240:-1,tile=8x1", "-frames:v", "1", sheet],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.getsize(sheet):
        raise UserError("Could not read frames from the clip: " + r.stderr[-200:])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.clip, "-vn", "-ac", "1", "-ar", "16000", audio], capture_output=True)
    print("contact sheet (one frame per second):", sheet)
    print("audio for transcription:", audio if os.path.isfile(audio) else "(the clip has no audio track)")
    print("Now look at the sheet: same face, outfit and room in every frame? Does the product keep its shape, with no label or letters?")
    print("Then transcribe the audio (any speech-to-text works, for example `pip install openai-whisper` then `whisper %s --model small --language en`)" % audio)
    print("and compare the words with your line: word for word, once, and the mouth stops when it ends.")
    return 0


# ---------------------------------------------------------------- example
def cmd_example(a):
    out = a.out or tempfile.mkdtemp(prefix="ugc-example-")
    os.makedirs(out, exist_ok=True)
    fid, product = "mirror-morning", DEFAULT_PRODUCT
    line = "Okay, I need to talk about this small thing, because I really did not expect it to matter this much."
    print("1. Formats:")
    cmd_formats(None)
    print("\n2. Opening lines:")
    cmd_hooks(argparse.Namespace(product=product, pain=None))
    cpath, apath = os.path.join(out, "creator.txt"), os.path.join(out, "ad.txt")
    print("\n3. Creator photo prompts (neutral base, then retouch):")
    cmd_creator(argparse.Namespace(format=fid, who=None, product=product, out=cpath))
    print("\n4. Ad prompt:")
    rc = cmd_ad(argparse.Namespace(format=fid, product=product, line=line, who=None, voice=None, seconds=8, out=apath))
    print("\n5. Check:")
    rc = cmd_check(argparse.Namespace(file=apath, seconds=8, mode="frame", images=1)) or rc
    print("\n6. Cost:")
    cmd_cost(argparse.Namespace(seconds=8, clips=1, image=1))
    print("\n7. Dry run of the quick TEST photo (nothing sent):")
    cmd_photo(argparse.Namespace(out=os.path.join(out, "creator.png"), prompt=None, prompt_file=cpath, ratio="9:16",
                                 resolution="2K", image=None, yes=False))
    print("\n8. Dry run of the clip (no key needed, nothing sent):")
    photo = os.path.join(out, "first-frame.png")
    open(photo, "wb").write(base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="))
    cmd_generate(argparse.Namespace(out=os.path.join(out, "clip.mp4"), seconds=8, ratio="9:16", prompt=None, prompt_file=apath,
                                    mode="frame", image=[photo], yes=False))
    return rc


def main(argv=None):
    p = argparse.ArgumentParser(prog="ugc.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("formats", help="list the 12 UGC formats").set_defaults(fn=cmd_formats)

    c = sub.add_parser("creator", help="neutral base prompt + retouch prompt for the creator photo (the video's first frame)")
    c.add_argument("--format", required=True)
    c.add_argument("--who", help='for example "a woman of about 22, messy bun"')
    c.add_argument("--product", help="default: " + DEFAULT_PRODUCT)
    c.add_argument("--out", help="save the prompt to this file")
    c.set_defaults(fn=cmd_creator)

    d = sub.add_parser("ad", help="prompt for the clip (Muse Video 2, frame mode), then lint it")
    d.add_argument("--format", required=True)
    d.add_argument("--product")
    d.add_argument("--line", required=True, help="the exact spoken line (no double quotes inside)")
    d.add_argument("--who", help="kept for symmetry with creator: the photo decides who it is")
    d.add_argument("--voice", help="age, accent, pace, tone")
    d.add_argument("--seconds", type=int, default=8)
    d.add_argument("--out")
    d.set_defaults(fn=cmd_ad)

    h = sub.add_parser("hooks", help="three opening lines in three styles")
    h.add_argument("--product", required=True)
    h.add_argument("--pain")
    h.set_defaults(fn=cmd_hooks)

    ph = sub.add_parser("photo", help="TEST ONLY: quick cheap creator still with Muse Image 2 (dry run unless --yes)")
    ph.add_argument("out", help="where to save the image")
    ph.add_argument("--prompt-file")
    ph.add_argument("--prompt")
    ph.add_argument("--ratio", default="9:16")
    ph.add_argument("--resolution", default="2K")
    ph.add_argument("--image", action="append", help="reference image, repeat for several")
    ph.add_argument("--yes", action="store_true", help="really send it and spend the money")
    ph.set_defaults(fn=cmd_photo)

    k = sub.add_parser("check", help="lint a prompt plus UGC warnings, before you spend anything")
    k.add_argument("file", help="prompt file, or - for stdin")
    k.add_argument("--seconds", type=int, required=True)
    k.add_argument("--mode", choices=["text", "frame", "reference"], default="frame", help="default frame, the UGC mode")
    k.add_argument("--images", type=int, default=1, help="how many images you will attach (default 1)")
    k.set_defaults(fn=cmd_check)

    o = sub.add_parser("cost", help="what a clip (and optionally stills) costs")
    o.add_argument("--seconds", type=int, required=True)
    o.add_argument("--clips", type=int, default=1)
    o.add_argument("--image", type=int, default=0, help="add this many stills at $0.01 each")
    o.set_defaults(fn=cmd_cost)

    g = sub.add_parser("generate", help="make a clip on your APIMart account (dry run unless --yes)")
    g.add_argument("out", help="where to save the mp4")
    g.add_argument("--seconds", type=int, required=True)
    g.add_argument("--ratio", default="9:16")
    g.add_argument("--prompt-file")
    g.add_argument("--prompt")
    g.add_argument("--mode", choices=["text", "frame", "reference"], help="default: frame when one image is given")
    g.add_argument("--image", action="append", help="the creator photo (first frame)")
    g.add_argument("--yes", action="store_true", help="really send it and spend the money")
    g.set_defaults(fn=cmd_generate)

    s = sub.add_parser("status", help="pick up a clip or photo by task id")
    s.add_argument("task_id")
    s.add_argument("--out", required=True)
    s.add_argument("--kind", choices=["video", "image"], default="video")
    s.set_defaults(fn=cmd_status)

    v = sub.add_parser("verify", help="contact sheet and audio of a finished clip, to check it")
    v.add_argument("clip")
    v.add_argument("--out", help="folder for the check files")
    v.set_defaults(fn=cmd_verify)

    e = sub.add_parser("example", help="the whole flow offline, nothing spent")
    e.add_argument("--out", help="folder to write into (default: a temporary one)")
    e.set_defaults(fn=cmd_example)

    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except UserError as ex:
        print(ex, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
