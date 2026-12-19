# The fast look
For channels or episodes with `"look":"fast"`. `R` as in SKILL.md. Moving footage beats stills: aim for at least half the shots.
In `check.jpg` the green ring is where the viewer looks (eye trace): it must sit on the thing the words are about and stay near the same place from one frame to the next. Wrong -> set `eye=`. Also fix title cards, the same shot twice, text over a face. Poses need a vector mouth: draw the character with NO mouth, then `R mouth NAME POSE X Y WIDTH` (percent; middle of the mouth, width about half the face or less; `--patch` paints over a mouth that is already there) and open the preview once.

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

## Directing the fast look
- **Show the word.** Each picture shows what is being said at that moment. Plan it with the line, not after.
- **Rhythm**: people must have time to see and read. A new picture every 2-4 s, text on screen at least 2 s, usually one shot per line and never more than 3. Go quicker only for a short list or a joke, slower for anything to learn. Cut on the word that matters (`@word`), not at the line start every time.
- **Eye trace**: decide for every shot the one thing to look at. Next shot: its point of interest in about the same spot, or a `whip`/`push` that carries the eye there. One thing to look at at a time: no stamp while a small detail matters.
- **Change size**: wide -> close -> detail. Never two shots of the same size and subject in a row.
- **Flow**: join shots that share a movement direction, shape, colour or action (hand reaches -> door opens).
- **Mix layouts**: at least 4 kinds in a clip; `host` in the same room at most a third of the shots, never 2 lines in a row; a `text` once or twice; `zoom @word` on 2-4 key words; `stamp` at most 5.
- Use a video moment once. `*yellow*` one key word in a line.

