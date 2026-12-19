# First run: make the channel (once)

## 1. Ask, in one message, then wait
Use your question tool if you have one. Offer the suggestions, accept anything. Never invent the answers.
1. **Character**: do you already have one (send the picture file), should I draw a new one (who or what is it: animal, person, object; clothes; personality), or no character at all?
2. **One or two?** Two lets them talk to each other.
3. **Art style** (skip if they have a picture and like its style): clean cartoon with thick outlines / anime / 3D clay / comic-book ink / watercolour / pixel art / describe your own.
4. **Channel**: name, what it is about (films, mysteries, knowledge, news, reviews, several...), language of the clips, and how they talk (polite, like friends, rude and funny, scary...).
5. **Voice**: their ElevenLabs account (best by far, advise it), their own recordings, or a free computer voice (flat, good for trying things out; `R voices LANG` lists them).
6. **Video library** (optional, strongly advised): a free Pexels key (pexels.com/api, sign-up is free) lets me find good footage by myself. They put `PEXELS_API_KEY=...` in `~/clip-studio/.env` themselves, never in chat. Without it only Wikimedia Commons is searched, which is much poorer.
Use defaults for the rest and say so: accent colour yellow, night sky, original music made by the skill.

## 2. Draw (only what they chose)
Have the `image-generator` subagent make each picture. Brief, filled in:
> Original character, [who], [clothes], [ART STYLE]. Waist-up, large head, facing the viewer, arms relaxed, whole head in frame, 3:4 portrait. Mouth closed in a small relaxed smile, clearly visible. Background one solid flat #00FF00, no shadow, no gradient.

Use #FF00FF when the character has green. Show the user the picture and get a yes before going on. Then, with that picture as reference, 1-2 more poses per character (e.g. `shock`, `laugh`; one pose makes a stiff clip): "same character, same style, same framing, only the expression and arms change, mouth closed". A backdrop is optional (without one there is a moving sky): "[place that fits the channel], [ART STYLE], no people, no text, 9:16", saved as `~/clip-studio/backdrop.jpg`.
Original characters only: no film or brand characters, no likeness of a real person other than the user with their own photo.
The user's own picture: copy it, have `image-generator` put it on the flat background without changing the character.

## 3. Draw the talking mouths
The mouth is not stretched or pasted: six mouths are drawn for the face, one sheet per pose.
1. `R host NAME POSE picture` (NAME in plain Latin letters) -> open the grid picture and read off, in percent: middle of the head (HX HY), width of the head with ears and a little room (HS), both pupils (X1 Y1, X2 Y2), width of one eye (EW; 0 when the eyes are closed or hidden).
2. `R face NAME POSE HX HY HS X1 Y1 X2 Y2 EW` -> open the check picture: whole head inside, red rings on the eyes. Wrong -> again with other numbers.
3. `image-generator`, with the `-head.png` it names as reference:
> Landscape 3:2, the highest resolution available, no text, no numbers. An animator's lip-sync sheet made from the reference: a grid of 3 columns x 2 rows, six equal square cells, no gaps, no borders. Every cell shows exactly the same head as the reference: same size, same position in the cell, same angle, same eyes, nose, colours, outlines, shading and same plain background. ONLY the mouth is redrawn, properly drawn by a professional character animator in the same style, with jaw, chin and cheeks fitting it naturally. Order, top row: 1 mouth closed, relaxed small smile; 2 small open mouth, speaking softly; 3 wide open happy "AH", dark inside, tongue, a little of the upper teeth. Bottom row: 4 "EE", wide smile, teeth showing and slightly parted; 5 "OH", rounded open mouth; 6 "OO", small pursed round mouth.
4. `R lips NAME POSE sheet.png` -> open the preview once. `STOP` names the cell that does not match: draw the sheet again. Out of picture quota: finish the main pose first, use one pose until the quota is back.

## 4. Write `~/clip-studio/channel.json`
```json
{"name":"Channel","about":"films","lang":"th","look":"cine","tone":"how they talk, words they use, words they never use",
 "accent":"#ffd23f","backdrop":null,"music":"auto","mood":"night",
 "cast":{"NAME":{"about":"one line of personality","poses":{"main":"default","shock":"bad news"},"color":"#ffffff",
   "voice":{"engine":"edge","id":"th-TH-NiwatNeural","rate":"+8%","pitch":"-5Hz"}}}}
```
- No character: `"poses":null`. Second character: caption `color` different from the first (e.g. `#8ff5ea`).
- `pitch` / `rate` make two characters from one free voice differ. ElevenLabs: `{"engine":"elevenlabs","id":"VOICE_ID","model":"eleven_v4"}`; the user puts `ELEVENLABS_API_KEY=...` in `~/clip-studio/.env` themselves. Never ask for the key in chat.
- `look`: `cine` (painted film, the default here) or `fast` (quick cuts of footage, see `references/fast.md`; its characters are drawn and fitted differently).
- `music`: `auto` (original, made by the skill), a file in `~/clip-studio` the user has the right to use, or null. `mood`: night, day, dark, warm.
Then `R channel`, and `R say NAME "a typical line"` for each character: give the user the files and ask if the voices fit.
