# First run: make the channel (once)

## 1. Ask, in one message, then wait
Use your question tool if you have one. Offer the suggestions, accept anything. Never invent the answers.
1. **Character**: do you already have one (send the picture file), should I draw a new one (who or what is it: animal, person, object; clothes; personality), or no character at all?
2. **One or two?** Two lets them talk to each other.
3. **Art style** (skip if they have a picture and like its style): clean cartoon with thick outlines / anime / 3D clay / comic-book ink / watercolour / pixel art / describe your own.
4. **Channel**: name, what it is about (films, mysteries, knowledge, news, reviews, several...), language of the clips, and how they talk (polite, like friends, rude and funny, scary...).
5. **Voice**: their ElevenLabs account (best by far, advise it), their own recordings, or a free computer voice (flat, good for trying things out; `R voices LANG` lists them).
6. **Video library** (optional, strongly advised): a free Pexels key (pexels.com/api, sign-up is free) lets me find good footage by myself. They put `PEXELS_API_KEY=...` in `~/clip-studio/.env` themselves, never in chat. Without it only Wikimedia Commons is searched, which is much poorer.
Use defaults for the rest and say so: accent colour yellow, background drawn in the same style, no music.

## 2. Draw (only what they chose)
Have the `image-generator` subagent make each picture. Brief, filled in:
> Original character, [who], [clothes], [ART STYLE]. Waist-up, large head, facing the viewer, arms relaxed, whole head in frame, 3:4 portrait. Draw NO mouth: smooth empty skin under the nose, a mouth is animated there later. Background one solid flat #00FF00, no shadow, no gradient.

Use #FF00FF when the character has green. Show the user the picture and get a yes before going on. Then, with that picture as reference, 1-2 more poses per character (e.g. `shock`, `laugh`; one pose makes a stiff clip): "same character, same style, same framing, only the expression and arms change, still no mouth". Backdrop: "[place that fits the channel], [ART STYLE], no people, no text, 9:16", saved as `~/clip-studio/backdrop.jpg`.
Original characters only: no film or brand characters, no likeness of a real person other than the user with their own photo.
The user's own picture: copy it, have `image-generator` put it on the flat background without changing the character, and use `--patch` below if it has a mouth.

## 3. Fit the mouth
For every pose: `R host NAME POSE picture` -> open the grid picture -> `R mouth NAME POSE X Y WIDTH` (percent; X Y = middle of the mouth, WIDTH usually half the face width or less) -> open the preview once. `NAME` in plain Latin letters.

## 4. Write `~/clip-studio/channel.json`
```json
{"name":"Channel","about":"films","lang":"th","tone":"how they talk, words they use, words they never use",
 "accent":"#ffd23f","backdrop":"backdrop.jpg","music":null,
 "cast":{"NAME":{"about":"one line of personality","poses":{"main":"default","shock":"bad news"},"color":"#ffffff",
   "voice":{"engine":"edge","id":"th-TH-NiwatNeural","rate":"+8%","pitch":"-5Hz"}}}}
```
- No character: `"poses":null`. Second character: caption `color` different from the first (e.g. `#8ff5ea`).
- `pitch` / `rate` make two characters from one free voice differ. ElevenLabs: `{"engine":"elevenlabs","id":"VOICE_ID","model":"eleven_v4"}`; the user puts `ELEVENLABS_API_KEY=...` in `~/clip-studio/.env` themselves. Never ask for the key in chat.
- `music`: a file in `~/clip-studio` the user has the right to use, or null.
Then `R channel`, and `R say NAME "a typical line"` for each character: give the user the files and ask if the voices fit.
