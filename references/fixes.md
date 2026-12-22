# Bad take: symptom, cause, ONE change

Labels: [official] Meta's guide, [tested] we ran it, [third party] someone else did. Test the fix on ONE take before you spend on a batch. Two failures of the same kind: change the approach (another mode, another engine), do not insist.

## UGC rows (first)
| Symptom | Likely cause | One change |
|---|---|---|
| It sounds like an ad | A polished line, a salesman voice, "perfect" claims [tested] | Write the line as a thought to a friend, with a small doubt in it; describe the voice as "casual, like telling a friend"; remove claims |
| Plastic skin | "perfect skin", "studio lighting", "cinematic", "8K" as empty labels [third party, tested] | Describe the real light and say "natural skin texture, pores, a little shine"; remake the photo first (realistic phone-photo base plus precise edit), because the clip copies it |
| The product changes shape or floats | Fine objects are a known weak point [official] | Name the shape and size once and again in the locks; keep it in one hand; bring it towards the lens only once; start from a photo where it is held well |
| Invented letters on the pack | The model writes text on any label it sees [official, tested] | Make the pack plain: "no label, no logo and no lettering" in the photo and "plain blank surface" in the clip; add the real label in your editor |
| It starts in silence | The first half second had no action [tested] | Write "already speaking, mid-sentence" and put the first words of the line in the acting note; shorten the line so it fits |
| The line is too long | More than about 2.5 words per second [tested, third party] | Cut to 20 words for 8 s, one idea, one line |
| The face is not the one in the still | The still was sent as a reference, not the first frame [tested] | Send exactly one image with `--mode frame` (the default in `generate`) |
| The video looks AI-made (plastic skin, studio light) | The first frame came from a generic image model and Muse Video 2 in frame mode inherits its look [tested] | Rebuild the photo from a realistic phone-photo base (several presets, same seed, most believable) and retouch only the product with a precise edit; do not use `ugc.py photo` for the final |
| It looks too clean, like a studio | The place was empty and tidy | Add two or three untidy real things and a window that is slightly too bright |

## Base rows
| Symptom | Likely cause | One change |
|---|---|---|
| The face drifts in shots that change framing a lot | Only the first frame comes from your photo | Keep one distance per clip; for a new distance make a new still |
| The set changes when the camera moves | The model invents what it has not seen [tested] | Move less, name what is behind, or use a still of the empty place |
| A small accessory twists or vanishes | Fine details are a known weakness [official] | Name it again in the locks and keep it in frame |
| People talk when nobody asked | Characters may speak on their own [official] | Add `No speech.` when there is no line |
| There is music although you wrote "no music" | It is sometimes ignored [official] | Remove words like "trailer" or "score"; if silence matters, replace the audio in your editor |
| The line comes out changed | A long line, or the line written twice in the prompt | One line, once, "says exactly this and nothing else" |
| The voice differs between clips | No reference audio at APIMart [official] | Describe the voice the same way every time |
| A cut nobody asked for | Long clips can add one [official] | `One continuous shot, no cuts.` and keep it near 8 s |
| Hands go wrong in fast action | A known weak point [official] | Slow the gesture, describe the contact, shorten it |
| A dark scene gets lit | The model adds fill light [official] | Start from a dark still as the first frame |
| `content_policy_violation` | The content filter, which varies [official] | Rewrite without famous names, brands or revealing clothing, and try once. Do not loop |
| Phones or screens appear that you did not ask for | The word "phone" is read literally [third party] | Describe the framing, not the device (unless the phone is the product) |
