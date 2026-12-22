# The UGC method

UGC (user-generated content) is a short clip that looks like a real person filmed it in a real room and is talking to a friend. The whole method is about NOT looking produced. Everything here was tested on Muse Video 2 in frame mode.

## The rules
1. **A real place people film in.** A bathroom, a parked car, a kitchen counter, a sofa. Name the small untidy things (a toothbrush cup, a parking ticket, a snack bowl). A tidy empty room looks like a render.
2. **The light that is really there.** A window on one side, a lamp, a flat overcast sky. Describe where it comes from and what it does to the face (a shine on the forehead, one cheek cooler). Never "studio lighting", "professional lighting" or "cinematic": they give a plastic, produced look.
3. **Front-camera framing.** Chest up, arm's length, a little off centre, the top of the head close to the top edge. Describe the framing, never the recording device: the word "phone" makes the model draw phones and screens.
4. **A believable exposure.** A slightly blown window, soft shadows, natural skin with pores and a little shine. No flawless skin.
5. **Start mid-sentence.** The person is already speaking in the first half second. A clip that starts in silence, with a smile and a pause, reads as an ad at once.
6. **One line, about 8 seconds, under about 2.5 words per second.** That is 20 words at most. Say it once, in double quotes, with "says exactly this, once, and her mouth stops when the line ends". Longer lines get words changed and a rushed voice.
7. **Describe the voice.** Age, accent, pace, tone ("casual, like telling a friend"). There is no reference audio at APIMart, so the voice comes from your words.
8. **The product moves at a set second.** It comes towards the lens at about second 3 and stays readable. The pack is plain: no label, no logo, no lettering (the model invents letters). If a label matters, add the real one in your editor afterwards.
9. **Sound is the room.** A tap, a car park hum, a blanket. Then "No music, no on-screen text."
10. **Locks, said positively.** Same face, same outfit, same room and light in every frame; the product keeps its shape and its plain surface.

## The two-step flow
1. The creator photo, itself in two steps (`ugc.py creator` writes both prompts):
   - (a) BASE: a realistic phone-photo portrait model (for example Soul by Higgsfield) with the NEUTRAL prompt: an invented person, pose, UGC framing (selfie, dashboard, counter), place and product. No light, colour, camera or era in it: the preset gives those. Try several presets or styles with the same seed and keep the most believable.
   - (b) RETOUCH: a precise edit of that photo with an image editor (for example GPT Image), only to clean the product (no letters, no logos) and what is wrong. Use "Precise photo edit of Image 1 ... keep Image 1's photographic texture, lens softness, depth of field, natural contrast and colour exactly", complexity low. Never "photorealistic", "sharp", "vivid" or "hyper-detailed".
   Look at it: real skin, plain pack, no invented letters. Redo it if not.
   Why not a generic image model for the final: Muse Video 2 in frame mode inherits the look of the first frame, so a plastic, studio-lit photo gives a video that looks AI-made at once (tested). `ugc.py photo` (Muse Image 2, $0.01) stays as a quick cheap test only.
2. The clip (Muse Video 2, frame mode, $0.10 for 8 s): `ugc.py ad`, `ugc.py check`, `ugc.py generate`. The photo becomes the first frame, so the face, outfit and room are fixed before the clip is paid for.

## The three opening lines
`ugc.py hooks` gives three styles. Try all three on the same photo:
- **Frustration:** names a small daily annoyance and promises to talk about it.
- **Direct opinion:** a hot take that a viewer can disagree with.
- **Already mid-action:** starts in the middle of showing something.
They are openings, not claims. They contain no results and no numbers.

## Cuts
For a longer piece, make several 8 s clips and change the distance between them: close, then a little wider, then close again (a new photo or crop for each, made with the same two steps). Same outfit named every time. Cutting every 3 to 4 s in the edit keeps the pace of the real thing.

## The honest part
- **An AI person cannot say they use a real brand.** A made-up face saying "I use [brand] every day" is a false testimonial. For a demo, keep the product unbranded.
- **A made-up person giving a testimonial** ("three weeks in", "it changed my life", "my skin has never...") is fine for a demo with no brand. It is not fine for a real brand's ad.
- **For a real brand:** label it as an ad, get the brand's agreement, and keep every claim true of the product (what it is, what it does, what it costs). No invented results, numbers or before and after.
- `ugc.py check` warns on all of these. A warning is a prompt to decide, not a ban.
- Check the rules where you publish (Meta, TikTok and YouTube all ask for a label on AI-made or paid content).
