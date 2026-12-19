---
name: agy-clip-story
description: Make a finished vertical (1080x1920) narrated short for TikTok, Reels or Shorts on any topic, as a painted cinematic film told by the user's own cartoon character with hand-drawn talking mouths and painted props, or by voice only, or as fast cuts of footage (word-timed lettering, sound effects, music, cover). Kinds - movie recap, true story or mystery, knowledge, how-to, news, product review, top list. Use when the user asks for ทำคลิป, คลิปเล่าเรื่อง, เล่าหนัง, สรุปหนัง, คลิปความรู้, รีวิวสินค้า, สรุปข่าว, faceless video, a new episode for their channel, or to set up or change its characters, voices or art style.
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
2. `R new ID` (e.g. `EP-001`), then add pictures, each with its own key: `R add ID A <URL or file>`. Films: official trailers. Other kinds: the user's own videos and photos first, then free-licence or official material, then pictures drawn by `image-generator` (one brief per picture, same art style, 9:16, no text; 2-4 per clip is plenty, and say in the caption that they are AI-drawn when the topic is real). Never draw real people or show a drawn picture as if it were a real photo. To look for free video: `R find ID "coffee pour" "tired office"` (2-5 short English searches: the action or thing on screen, not the idea), open `found.jpg`, then `R add ID KEY NUMBER`. Footage is optional in the painted look: props carry most lines, 2-5 pieces of footage or drawn scenes make it richer. Videos: open the sheet(s): label = start second (length). `a` / `end` pairs = the scene changes inside, so use the time nearest the picture you want.
3. Read `references/script.md` once per session. Write the spoken lines first as plain text, run its final test on them and rewrite what fails; only then add pictures and write `episodes/ID/episode.json` (format below). Parts that must not be shown (film endings, private details) go in `ban`.
4. `R make ID`, open `check.jpg`. Each picture must show what is being said at that moment. Fix: wrong picture for the words, a prop that comes too early or late (`@word`), text too long for its prop, lettering over a face, subject cut off (`cx`), burned-in text in footage.
5. `R render ID`. Report the path of `out/ID.mp4`, `cover.png`, `caption.txt`, the length, and anything it printed after `CHECK`. You cannot hear it: say so, and ask the user to listen once. Never post it anywhere.

## Look
`"look"` in `channel.json` (or one episode): `cine` = this page. `fast` = quick cuts of footage with a small character, for film recaps and news: read `references/fast.md` instead of the format below.

## episode.json
```json
{"title":"Title","sources":["https://..."],"ban":[["A",92.3,94.9]],"mood":"night",
 "caption":"post text + hashtags",
 "cover":{"text":["line one","*big line*"]},
 "lines":[
  {"who":"NAME","say":"short words *BIG WORD*","see":"close"},
  {"who":"NAME","say":"...","show":["laptop | typed text @word","robot @word"]},
  {"who":"NAME","say":"...","see":"full A 12.5"},
  {"who":"NAME","say":"...","show":["paper | row one | row two @word","then phone A 30 @word","ok @word"]}]}
```
- `who` a cast name. `say` is spoken and lettered on screen: `*word*` slams in large (one per line, the word that matters), `|` forces a break, the rest is small and timed by itself. `read` = other spelling for the voice only (foreign names); `gap` = seconds of silence before the line.
- `see` = the picture. Left out: the character talks in a wide or medium view that varies by itself. `close` = face close-up, for hooks, reactions and jokes. `full KEY SECOND` = footage or a drawn scene on the whole screen, small talking character in the corner; add `solo` when the picture already shows the character. A list makes several shots; `@word` starts a shot on that word. `pose=NAME` picks a pose.
- `show` = painted props that come in on the word: `NAME [KEY SECOND] | text | text @word`. Up to 3 stand together; `then` clears them for the next. Entry, motion and a fitting sound are automatic (`in=drop|fly|pop|rise` to choose). Text rows are short: 1-3 words.
  - with text: `laptop` `phone` (typed) `paper` (written, 1-5 rows) `bubble` `box` `folder` `drawer` `block` (`block | 1 | 2 | 3` = three blocks)
  - with footage: `laptop A 3`, `phone A 3`, `frame A 0`, `film A 2 A 9 A 15`, `photo A 3` (plain)
  - others: `clock | 3:00` `scissors` `mic` `wave` (moves with the voice) `headphones` `robot` `robot-writing` `robot-puzzled` `pillow` `ok` `no`
  - the user's own, see below. `R props` lists all.
- `mood`: `night` `day` `dark` `warm` (sky colours and music). `music`: `auto` (an original score made for the length, free to use), `auto:warm|bright|tense`, a file in the studio folder, or null. `"calm":true` = only soft dissolves, for serious topics. `"ambience":"rain/window"` = a quiet place under the clip.
- `fx`: only `sound ID @word` for an extra effect (`R sounds WORDS` finds one). Changes of scene, props, typing and big words already have their own sounds.
- Own recording for a line: `episodes/ID/voice/NN.wav` (line number). It replaces the computer voice.
- Cover: a large character on the clip's colours, first rows small, `*row*` big; `"poses":{"NAME":"pose"}`. `{"film":"A","at":80,"text":[...]}` uses a frame instead.
- Without a character every line needs `see` footage or `show` props.

## New props for a topic
When a clip needs objects that are not in the list, draw ONE sheet for up to 9 of them, not one picture each. Brief for `image-generator`, filled in, with the character's picture as reference:
> A prop sheet in exactly the art style of the reference (same outlines, shading, colours). [N] separate objects in a grid of 3 columns, reading order: 1 [object], 2 [object], ... One object per cell, centred, whole, wide empty space around each, no shadow on the ground, no text, no letters, no character. Background one solid flat #00FF00. Square picture, highest resolution.

Then `R props SHEET.png name1 name2 ...` (same order, small Latin letters), open the sheet it names once, use them in `show`. They stay for every later clip.
