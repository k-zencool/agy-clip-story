---
name: agy-clip-story
description: Make a finished vertical (1080x1920) narrated short for TikTok, Reels or Shorts on any topic, in fast "retention editing" style, told by the user's own talking cartoon character or by voice only (moving mouth, word-timed captions, sound effects, cover). Kinds - movie recap, true story or mystery, knowledge, how-to, news, product review, top list. Use when the user asks for ทำคลิป, คลิปเล่าเรื่อง, เล่าหนัง, สรุปหนัง, คลิปความรู้, รีวิวสินค้า, สรุปข่าว, faceless video, a new episode for their channel, or to set up or change its characters, voices or art style.
---
# Narrated shorts

One command line does the work; you write one JSON file per clip. `R` below means `python3 <this skill's folder>/clip.py` (Windows: `python`).
User files live in `~/clip-studio`, or `$CLIP_STUDIO` when set (`channel.json`, `cast/`, `episodes/ID/`), never in the skill folder. Talk to the user in their language, short.

## Save tokens (always)
- Never read `engine/`, `build/`, `cache/` or `timing.json`. Trust one-line outputs; `STOP:` lines say what to fix, fix `WARN ... almost black`; other `WARN` lines matter only if the picture suffers.
- Pictures to open per clip: one scene sheet set per video, one `check.jpg` per `make`, `look` only for a spot you doubt. Aim for at most 3 `make` rounds.
- Write the whole `episode.json` in one go, then edit single lines. Unchanged voices and cuts are cached. No subagents except `image-generator`.

## Start
1. `R channel`. "Not set up yet" -> tell the user it takes a few minutes, run `R setup`, then `R channel` again.
2. "No channel yet" -> do `references/first-run.md` (interview, characters, voices), then continue with the clip they asked for.
3. "channel OK" -> go straight to the clip. No more setup questions.

## A clip
1. **Topic.** The user names it, or offer 3 and let them pick. Check facts on the web (2 sources) and put the links in `sources`. Clips about the user's own product or story: facts come from the user, ask for what is missing.
2. `R new ID` (e.g. `EP-001`), then add pictures, each with its own key: `R add ID A <URL or file>`. Films: official trailers. Other kinds: the user's own videos and photos first, then free-licence or official material, then pictures drawn by `image-generator` (one brief per picture, same art style, 9:16, no text; 8-12 per clip is plenty, and say in the caption that they are AI-drawn when the topic is real). Never draw real people or show a drawn picture as if it were a real photo. To look for free video: `R find ID "coffee pour" "tired office"` (2-5 short English searches: the action or thing on screen, not the idea), open `found.jpg`, then `R add ID KEY NUMBER`. Moving footage beats stills: aim for at least half the shots. Videos: open the sheet(s): label = start second (length). `a` / `end` pairs = the scene changes inside, so use the time nearest the picture you want.
3. Read `references/script.md` once per session. Write the spoken lines first as plain text, run its final test on them and rewrite what fails; only then add pictures and write `episodes/ID/episode.json` (format below). Parts that must not be shown (film endings, private details) go in `ban`.
4. `R make ID`, open `check.jpg`. The green ring is where the viewer looks (eye trace): it must sit on the thing the words are about, and stay near the same place from one frame to the next. Wrong -> set `eye=`. Also fix: wrong picture for the words, subject cut off (`cx`), title cards or burned-in text, same shot twice, text over a face.
5. `R render ID`. Report the path of `out/ID.mp4`, `cover.png`, `caption.txt`, the length, and anything it printed after `CHECK`. You cannot hear it: say so, and ask the user to listen once. Never post it anywhere.

## episode.json
```json
{"title":"Title (2026)","sources":["https://..."],"ban":[["A",92.3,94.9]],
 "caption":"post text + hashtags",
 "cover":{"film":"A","at":80.2,"cx":50,"text":["line one","*line two*"]},
 "lines":[
  {"who":"NAME","say":"first words, *yellow words*|forced caption break","see":["full A 79.5","full A 64 fx=whip @yellow"],"fx":["stamp BIG WORDS @yellow"]},
  {"who":"NAME","say":"...","see":"box A 53.6 cx=40","pose":"shock","fx":["tag Name | role"]}]}
```
- `who` a cast name. `say` is spoken and captioned; `read` = other spelling for the voice only (foreign names); `gap` = seconds of silence before the line.
- `see` a shot or a list; new shots start evenly over the line, or on a word with a final `@word`. KEY SECOND = footage and start second (pictures: 0).
  - `full A 12.5` fills the screen, small character in the corner. `box A 12.5` footage on top, big character below. `card A 0` a floating tilted photo, best for pictures. `split A 3 B 8` two at once, for comparing. `text BIG | WORDS` full-screen lettering, 1-3 very short rows, for a punchline or number. `host` the character alone, `host A 12.5` with that footage behind.
  - `eye=X,Y` the point people should look at, percent of the source picture (`eye=30,40>60,45` when it moves). Faces and movement are found by themselves; set it when the ring is wrong, always for screens, text and products. Framing, zoom centre and the place of overlays follow it, and the next shot is framed to start where this one left the eye.
  - `fx=` how it arrives: `cut whip push zoom spin wipe flash dip glitch`. Left out = chosen for you: hard cuts inside a line, a moving change when a new line brings a new place. Set it only for a reason (`spin`/`glitch` at most once or twice a clip).
  - `cam=` camera: footage `in out left right up tilt hold`, character `wide close side low`. Left out = it varies and re-frames long shots every 2-4 s by itself. Screens and text: `cam=in`.
  - `solo` hides the small corner character: use it when the picture already shows the character or needs the whole screen.
  - `cx=0..100` crop centre by hand, `pose=`.
- `"calm":true` in the episode or channel: no automatic moving transitions, for serious topics.
- `fx` overlays, each with an optional `@word`: `stamp TEXT`, `tag NAME | ROLE`, `score 24% critics | 81% viewers`, `zoom` (camera punches in on that word), `shake`, `sound ding|pop|hit|whoosh|riser|static|shutter|key|click|clap|drum`, or any of 800 recorded-quality effects by id (`sound door/creak`; find one with `clip.py sounds WORDS`, English). One or two a line, not on every line. Use `score` on a `host` line, so it never covers a face.
- `"ambience":"city/distant"` in the episode: a quiet place under the whole clip (`rain/window`, `night/crickets`, `cafe/busy`, `room_tone/quiet`, ...). Every sound needs a cause on screen; 1 effect a line is plenty.
- Own recording for a line: put it in `episodes/ID/voice/NN.wav` (line number), it replaces the computer voice.
- A channel without pictures uses only `full` and `box`.
