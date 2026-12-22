#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 LOWLIGHT STUDIO
"""
selftest.py: offline test of every command of ugc.py. No network, no key, nothing spent.

    python3 scripts/selftest.py

It checks the RESULTS (the numbers, the prompts, the verdicts, the request that would be sent), not only that the commands run.
Exit 0 = the skill works on this machine.
"""
import base64, json, os, re, shutil, subprocess, sys, tempfile

if "--help" in sys.argv or "-h" in sys.argv:
    print(__doc__)
    sys.exit(0)

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, "ugc.py")
LIB = os.path.join(os.path.dirname(HERE), "library", "formats.json")
TMP = tempfile.mkdtemp(prefix="ugc-selftest-")
checks = []


def check(name, cond, detail=""):
    checks.append(bool(cond))
    print(("  ok   " if cond else "  FAIL ") + name + ("" if cond or not detail else ": " + str(detail)[-300:]))


def run(*args, env=None):
    e = dict(os.environ)
    e.pop("APIMART_API_KEY", None)
    e.update(env or {})
    r = subprocess.run([sys.executable, ENGINE, *args], capture_output=True, text=True, timeout=120, env=e)
    return r.returncode, r.stdout + r.stderr


def write(name, text):
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write(text)
    return p


ugc_banned = r"light|lighting|lamp|bulb|glow|neon|daylight|sun|golden|warm|cool|camera|lens|grain|film|35\\s?mm|vintage|retro|cinematic|photorealistic|sharp|vivid|hyper|morning|evening|night|afternoon|dusk|dawn"
LINE = "Okay, I need to talk about this small thing, because I did not expect it to matter."
try:
    code, out = run("--help")
    check("the engine answers --help and names its commands",
          code == 0 and all(c in out for c in ("formats", "creator", "ad", "hooks", "photo", "check", "cost", "generate", "verify", "example")), out)

    formats = json.load(open(LIB, encoding="utf-8"))["formats"]
    code, out = run("formats")
    check("formats lists all of them with id and seconds", code == 0 and all(f["id"] in out for f in formats) and len(formats) == 12, out)

    # cost, exact and rounded up
    code, out = run("cost", "--seconds", "8")
    check("8 s costs $0.10", code == 0 and "Total: $0.10" in out, out)
    code, out = run("cost", "--seconds", "8", "--image", "1")
    check("8 s plus one still costs $0.11", code == 0 and "Total: $0.11" in out, out)
    code, out = run("cost", "--seconds", "3")
    check("a clip shorter than 4 s gives a plain error", code == 2 and "4 to 30" in out and "Traceback" not in out, out)

    # creator prompt
    f0 = formats[0]
    cfile = os.path.join(TMP, "creator.txt")
    code, out = run("creator", "--format", f0["id"], "--out", cfile)
    ctext = open(cfile, encoding="utf-8").read() if os.path.isfile(cfile) else ""
    rfile = os.path.join(TMP, "creator-retouch.txt")
    rtext = open(rfile, encoding="utf-8").read() if os.path.isfile(rfile) else ""
    check("creator writes a NEUTRAL base prompt: place, 9:16, plain pack, no phone",
          code == 0 and "No other text anywhere in the image." in ctext and "9:16" in ctext and "invented person" in ctext
          and not re.search(r"phone", ctext, re.I) and "no label, no logo and no lettering" in ctext, ctext)
    banned = re.compile(r"\b(%s)" % ugc_banned, re.I)
    leaks = []
    for f in formats:
        pth = os.path.join(TMP, "n-%s.txt" % f["id"])
        run("creator", "--format", f["id"], "--out", pth)
        t = open(pth, encoding="utf-8").read()
        m = banned.findall(t)
        if m:
            leaks.append((f["id"], m))
    check("the base prompt of all 12 formats has no light, colour, camera or era words", not leaks, leaks)
    check("creator also writes the retouch prompt with the texture phrase, complexity low, no forbidden words",
          "Precise photo edit of Image 1" in rtext and "photographic texture, lens softness, depth of field, natural contrast and colour exactly" in rtext
          and "Complexity low" in rtext and not re.search(r"photorealistic|sharp|vivid|hyper-detailed", rtext, re.I), rtext)
    check("creator says that photo is only a test option and points to the two steps",
          "NEUTRAL base prompt" in out and "Step (b)" in out and "TEST only" in out, out)
    code, out = run("creator", "--format", "nope")
    check("an unknown format gives a plain error", code == 2 and "formats" in out and "Traceback" not in out, out)

    # ad prompt
    afile = os.path.join(TMP, "ad.txt")
    code, out = run("ad", "--format", f0["id"], "--product", "a small tin of lip balm", "--line", LINE, "--out", afile)
    atext = open(afile, encoding="utf-8").read() if os.path.isfile(afile) else ""
    check("ad prompt has the line exactly once, 'first frame', 'No music', 'No on-screen text' and no banned words",
          code == 0 and atext.count(LINE) == 1 and "first frame" in atext and "No music" in atext and "no on-screen text" in atext
          and "says exactly this, once" in atext and "mouth stops when the line ends" in atext
          and not re.search(r"cinematic|studio lighting|commercial|\bad\b|\bphone\b", atext, re.I), atext)
    check("ad prints its own lint verdict", "Lint: OK" in out, out)
    code, out = run("ad", "--format", f0["id"], "--line", "")
    check("ad without a line gives a plain error", code == 2 and "--line" in out and "Traceback" not in out, out)

    # every format makes a clean ad prompt
    bad_ones = []
    for f in formats:
        p = os.path.join(TMP, "ad-%s.txt" % f["id"])
        code, out = run("ad", "--format", f["id"], "--line", LINE, "--seconds", str(f["seconds"]), "--out", p)
        code2, out2 = run("check", p, "--seconds", str(f["seconds"]), "--mode", "frame", "--images", "1")
        if code != 0 or code2 != 0 or "SERIOUS" in out + out2:
            bad_ones.append(f["id"])
    check("every format builds an ad prompt with 0 SERIOUS", not bad_ones, bad_ones)

    # hooks
    code, out = run("hooks", "--product", "a ceramic mug", "--pain", "cold coffee")
    check("hooks prints three styles and uses the pain", code == 0 and all(k in out for k in ("frustration", "direct opinion", "mid-action")) and "cold coffee" in out, out)

    # check: UGC warnings
    code, out = run("check", afile, "--seconds", "8")
    check("a clean ad prompt is OK with no warnings", code == 0 and "OK" in out and "WARNING" not in out, out)
    brand = write("brand.txt", 'She is already speaking, mid-sentence, as in the first frame. She says "I use my AirPods every day." No music, no on-screen text.')
    code, out = run("check", brand, "--seconds", "8")
    check("check flags a real brand", "AirPods" in out and "AI person cannot honestly say" in out, out)
    testi = write("testi.txt", 'She is already speaking, mid-sentence, as in the first frame. She says "Three weeks in, it changed my life." No music, no on-screen text.')
    code, out = run("check", testi, "--seconds", "8")
    check("check flags a testimonial claim", "testimonial claim" in out and "never for a real brand" in out, out)
    fast = write("fast.txt", 'She is already speaking, mid-sentence, as in the first frame. She says "' + " ".join(["word"] * 30) + '" No music, no on-screen text.')
    code, out = run("check", fast, "--seconds", "8")
    check("check flags a line that is too fast (30 words in 8 s)", "3.8 per second" in out, out)
    polish = write("polish.txt", "She is already speaking, mid-sentence, as in the first frame. Studio lighting, flawless skin, a commercial look. No music, no speech, no on-screen text.")
    code, out = run("check", polish, "--seconds", "8")
    check("check flags polish words", "studio lighting" in out and "flawless" in out and "commercial" in out, out)
    cold = write("cold.txt", 'A woman sits on a sofa and says "Hello there." No music, no on-screen text.')
    code, out = run("check", cold, "--seconds", "8")
    check("check flags a start that is not mid-action", "no mid-action start" in out, out)
    ph = write("phone.txt", "She is already speaking, mid-sentence, holding a smartphone. No music, no speech, no on-screen text.")
    code, out = run("check", ph, "--seconds", "8")
    check("check keeps the phone warning", "phone" in out and "WARNING" in out, out)
    code, out = run("check", afile, "--seconds", "40")
    check("a 40 s clip is SERIOUS", code == 1 and "4 to 30" in out, out)

    # dry runs: nothing sent, model ids shown
    png = os.path.join(TMP, "frame.png")
    open(png, "wb").write(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="))
    pout = os.path.join(TMP, "p.png")
    code, out = run("photo", pout, "--prompt-file", cfile)
    check("photo is a dry run: muse-image-2-ext, $0.01, nothing written",
          code == 0 and "Dry run" in out and '"model": "muse-image-2-ext"' in out and "$0.01" in out and not os.path.exists(pout), out)
    check("photo prints the test-only warning", "test only: a Muse Image photo as first frame makes the video look AI-generated; use a real-photo base + precise edit for the final" in out, out)
    code, out = run("photo", pout, "--prompt-file", cfile, "--image", png)
    check("photo with a reference sends it as base64 in the request", code == 0 and "1 image(s), base64" in out, out)
    vout = os.path.join(TMP, "o.mp4")
    code, out = run("generate", vout, "--seconds", "8", "--prompt-file", afile, "--image", png)
    check("generate is a dry run: muse-video-2-ext, frame, $0.10, nothing written",
          code == 0 and "Dry run" in out and '"model": "muse-video-2-ext"' in out and '"generation_type": "frame"' in out and "$0.10" in out and not os.path.exists(vout), out)
    code, out = run("generate", vout, "--seconds", "8", "--prompt-file", afile, "--image", png, "--yes")
    check("generate --yes without a key stops with a plain message", code == 2 and "APIMART_API_KEY" in out and "Traceback" not in out, out)
    code, out = run("photo", pout, "--prompt-file", cfile, "--yes")
    check("photo --yes without a key stops with a plain message", code == 2 and "APIMART_API_KEY" in out and "Traceback" not in out, out)

    # verify: only when ffmpeg exists
    if shutil.which("ffmpeg"):
        clip = os.path.join(TMP, "clip.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=duration=3:size=160x90:rate=24",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=3", "-shortest", "-pix_fmt", "yuv420p", clip], capture_output=True)
        code, out = run("verify", clip)
        check("verify makes a contact sheet and an audio file",
              code == 0 and os.path.getsize(os.path.join(TMP, "clip-check", "frames.png")) > 0 and os.path.getsize(os.path.join(TMP, "clip-check", "audio.wav")) > 0, out)
    else:
        print("  skip verify (ffmpeg is not installed: it is optional)")

    code, out = run("example", "--out", os.path.join(TMP, "example"))
    check("example runs the whole flow offline and writes both prompts",
          code == 0 and out.count("Dry run: nothing was sent") == 2 and os.path.getsize(os.path.join(TMP, "example", "ad.txt")) > 300
          and os.path.getsize(os.path.join(TMP, "example", "creator.txt")) > 300, out)
finally:
    shutil.rmtree(TMP, ignore_errors=True)

print("%d/%d checks passed" % (sum(checks), len(checks)))
sys.exit(0 if all(checks) else 1)
