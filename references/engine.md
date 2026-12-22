# Muse Video 2: what it is and what it accepts

Checked on 17 Dec 2026 against Meta's and APIMart's own documentation. Labels: [official] from Meta or APIMart, [tested] we ran it, [third party] someone else ran it.

## Two products with similar names (do not mix them)
- `muse-video-2-ext` at APIMart: what this skill uses. Fewer features. [official]
- `muse-video-2.0` in Meta's own API: more capable (20 reference images, 5 reference videos, 5 reference audios, continue a clip, edit a clip). APIMart does not expose those. Anything a guide says about reference audio, editing or extending a video cannot be done through APIMart. [official]
- Muse Video 1 (`muse-video-ext`, clips of 2 to 10 s, 9 images, July 2026) is the older model. A guide that talks about 2 to 10 second clips is about that one: ignore it.
- Muse Image is a separate still-image model.

## Parameters at APIMart [official]
| Field | Values |
|---|---|
| Send | POST https://api.apimart.ai/v1/videos/generations with an `Idempotency-Key` header (a new UUID per generation) |
| Poll | GET https://api.apimart.ai/v1/tasks/{id} every 5 to 10 s; the video is in `data.result.videos[0].url[0]`; after a timeout do not resend, poll the same task |
| `duration` | whole number, 4 to 30 (default 10) |
| `resolution` | 720p only (asking for more still returns 720p) |
| `aspect_ratio` | 1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3, 21:9, auto |
| `image_urls` | up to 10 images, PNG/JPEG/WebP, 11 MiB combined, data URIs work |
| `generation_type` | left out = text to video. `frame` = EXACTLY 1 image, used as the first frame. `reference` = 1 to 10 images used only as references. Images sent with no type: the first is the first frame, the rest are references |
| Audio | always on (24 fps, AAC) |
| Not available | seed, negative prompt, last frame, reference video or audio, masks, edit, extend |
| Safety | a content filter: the same prompt can pass once and fail once (`content_policy_violation`, not retryable). It blocks famous people, national politicians, characters owned by big studios, sexual content involving minors, realistic deception |

Output: MP4, H.264, 720x1280 for 9:16, 24 fps, AAC audio. Usual render: 30 to 90 seconds per short clip.

## Price
$0.012 per second at 720p on APIMart: 4 s $0.05, 8 s $0.10, 15 s $0.18, 30 s $0.36 (rounded up to the cent). Read from the APIMart catalogue, not from an invoice: your dashboard is the final word. Meta's own API is higher per second. A clip is cheap; the real cost is retakes, so judge a prompt over several takes and budget for them.

## What it does well and badly
Well [official, third party]: dialogue with lips that follow the quoted line (6 of 6 lines came out word for word in our tests), coherent ambient sound, hard cuts at timestamps (about 16 shots of 1.5 s per request, cuts land within about half a second), long single shots, 2D and stylised animation, short exact sentences of lettering.

Badly [official, third party]: spelling of signs is not guaranteed in every frame; small accessories and fine details can vanish; more than about 12 people blend faces; fast action and handling objects (limbs that melt, feet that slide); props that disappear across a cut; clips over 13 s with a dense script skip shots; audio is sometimes noisy; it can cut about one frame before the second you asked for; "no music" is sometimes ignored; it adds fill light to dark scenes; 720p only.

Best use [third party, our tests]: fast social content and UGC-style clips from your own photo. For big effects or auditioned cinema, other engines may do better: compare on your own shot.

## Short or long?
Meta's advice: up to about 12 s, one shot. 13 to 29 s, still one shot (check and repair the second half). Past 30 s you need extension, which APIMart does not offer. So through APIMart a 15 to 30 s piece is either ONE multi-shot clip with timestamps (3 to 6 shots per 15 s) or several clips of 8 to 10 s joined outside, each starting from the last frame of the one before or from a new photo. A multi-shot clip is cheaper and keeps identity (only shot 1 comes from your photo); joined clips give you a retake per shot. Choose once per project.
