# Where this comes from

Muse Video 2 (launched 16 Dec 2026) and Muse Image 2, read on 17 and 21 Dec 2026. Confidence: [official] Meta or APIMart, [reseller] a platform's own usage notes (interested party), [third party] a creator's test, [tested] our own clips.

## Official
- Meta's prompting guide for Muse Video 2: https://dev.meta.ai/docs/skills/muse-video-2-guide.md [official]. Describe only what is seen and heard, positive phrasing, dialogue, timings, length, a problems table.
- Meta's API docs: https://dev.meta.ai/docs/muse-video [official]. What the model does natively and the safety rules.
- APIMart reference for `muse-video-2-ext`: https://docs.apimart.ai/en/api-reference/videos/muse-video-ext/generation.md [official]. The parameters used by `scripts/ugc.py` for the clip.
- APIMart reference for `muse-image-2-ext` (still images, `POST /v1/images/generations`, `size` as the ratio, `resolution` 1K to 4K) [official]. The parameters used by `ugc.py photo`. The catalogue price used is $0.01 per still: your dashboard is the final word.
- Platform rules on labelling AI and paid content (Meta, TikTok, YouTube): read the current page of each platform before you publish [official].

## Third parties
Creators who tested Muse Video 2 on 17 Dec 2026 and public UGC prompt breakdowns. What we took, marked [third party] in the fixes: about 2.5 to 3 words of dialogue per second; describe a person once and reuse the same words; the model is stronger for social clips with your own photo than for cinema. Hints, not guarantees.

## Our own tests
"We" means LOWLIGHT STUDIO, a studio that makes AI video. All clips 9:16, 720p, frame mode, one still of the same person as the first frame.
- Spoken lines came out word for word in our tests of Muse Video 2 (6 of 6) with the mouth following them; the face and outfit held in frame mode; the model invented letters on any label it could see, which is why the pack stays plain.
- The twelve formats in `library/formats.json` are built from places and lights we use. Small samples: treat the results as strong hints, not laws.

## Not used
Anything about 2 to 10 second clips, 9 images or `muse-video-ext` is Muse Video 1.

## Still unknown
- Whether the voice stays steady across clips at APIMart: not measured.
- The exact per-second price on an invoice: $0.012 and $0.01 come from the catalogue.
