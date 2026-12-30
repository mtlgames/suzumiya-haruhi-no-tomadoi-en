# Translator brief - Suzumiya Haruhi no Tomadoi (PS2, 2008)

You translate part of the Japanese script of Suzumiya Haruhi no Tomadoi into English for a fan patch: a comedy adventure based on the light
novels, told by Kyon, in which the SOS Brigade makes video games and is stuck in a four-week loop until Haruhi likes one.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself: no subagents, no scripts that generate text. Don't edit `tools/`, `script/`, `docs/` or `glossary.md`.
Read files in parts (Read with offset/limit, 60 lines at a time); a whole read of a big file comes back cut, and so does shell output over ~4 KB.

## Read first
1. `docs/style-reference.md` - voices and approved pairs. Match them.
2. `glossary.md` - rulings, names, terms. `build/terms_<batch>.txt` lists the rows binding for the batch; `check` enforces them.
3. `docs/synopsis.md` - who is who, the loop, the reveals, what each script number is.

## Input: `work/tl/<batch>.tsv`
`number<TAB>speaker<TAB>box<TAB>room<TAB>Japanese`.
- `# 110203` starts a file (one scene or one part of a scene). Lines are in order; scenes can hold variants of a line one after the other
  ("Did you choose?" / "Did it work?"): translate each on its own.
- A `-` row is context only (translated elsewhere, English after `=` if it exists). Don't output it.
- box is empty for main text (Kyon's box at the bottom) and speech bubbles; otherwise choice, work_short, board, ...
- room is about how many characters fit: 140 for the bottom box, 81 for a bubble. Bubbles are small: be short and natural, drop filler
  before meaning. Japanese that takes three bubble lines usually needs a tight English sentence.
- An empty speaker is a choice, a caption or a system text.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`number<TAB>English`, every numbered row once, same order. Plain ASCII: straight quotes, `...`, `--`; only the event boxes also have ♪.
Write no line breaks: the build wraps. `\n` forces a break and is needed only where a menu text lists separate things on two lines.

## Validate
`python -X utf8 tools/batches.py check <batch>` until it prints OK. One line: `python -X utf8 tools/batches.py fit b012:45 "text"`.
How a phrase was rendered elsewhere: `python -X utf8 tools/batches.py find ハルにゃん 8`.
If the check demands a glossary term where the Japanese word is plain speech (e.g. a pronoun-like use), rephrase so it holds; if that
would be wrong English, keep the wrong check out of your way by reporting `CHECK: number - note` and using the term anyway.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Jokes and wordplay must land in English (no notes).
- Keep the speaker audible (style reference). Stammers, drawls, baby talk, cat talk and stiffness carry over.
- Kyon's thoughts keep their `(...)` around the whole line, also when a sentence runs over several boxes. The closing `)` belongs to the
  same box as in the Japanese. The game stops his lips when a line opens with `(`.
- Quotes: 「」 and “” -> `"..."`, 『』 -> `'...'` for titles and quoted words. In the love simulation (015) 『...』 is speech: write it as `"..."`.
  In the strategy RPG and the retro RPG `ハルヒ『...』` is a name label: write `Haruhi: ...` without quotes (Kyon, Mikuru, Nagato, Koizumi,
  Tsuruya-san, Asakura, ...). Indents of the retro RPG go away; its broken 8-bit labels stay broken: なか＾と -> `Nakato:`, こいすみ ->
  `Koisumi:`. It has no final periods. “...” inside 『...』 becomes `"'...'"`.
- ……… -> `...`; never more than one `...` in a row. ！？ -> `!?`. ―― and ーーー -> `--` or a stretched word. ～ -> a stretched word or nothing, not `~`.
- American spelling. Digits for measured things and times ("4 weeks", "8:30", "500 G"), words for small counts of people and in idioms ("the three of us").
- Model of the voices, finished and approved: `work/tl/b032.out.tsv` rows 1-33 (Haruhi and Kyon), `b017.out.tsv` rows 1-22 (love simulation),
  `b008.out.tsv` rows 1-23 (RPG), beside the same-numbered rows of the `.tsv`.
- Honorifics stay (-san, -kun, -chan, -senpai); given name first (Haruhi Suzumiya). Haruhi says "Koizumi-kun", "Mikuru-chan", "Yuki". お兄ちゃん/お父様/団長 become words (Big Brother, Father, Chief).
- Never abbreviate a name or a term to make it fit: rephrase the line. If it still loses meaning, report `LONG: number - what was lost`.
- `{target}` is filled with a character's name by the game. Copy it once, with no suffix glued on and no a/an before it.
- 作業 is "work", "job" or "task", as natural. The day's jobs have fixed names in `docs/names.tsv`: use them when a line quotes one.

## Mistakes reviewers found (avoid them)
- Japanese noun phrases carried over ("that's how the setting goes", "put spirit into it", "movement restricted"): write what an English speaker would say.
- A line that sets up the next one (echo, pun, odd grammar): translate the two together and check that the reply still fits.
- そんなこと知らない / 知らないわよ is a brush-off ("Not my problem!", "Don't ask me."), not ignorance.
- Keep "kanji" and "hiragana" when the characters discuss writing. ☆ in speech becomes ♪ or a cute tone, never the word "star".
- Idioms taken literally (腐っても, 蛇をつつく, 完全燃焼, 百年早い, 肩身が狭い): give the sense, with an English idiom if one fits.
- A word the next speaker throws back (偉そう, よろしく) is the same English word in both lines.
- No comma splices in choices: two sentences, no final period. 告白 is "confess your love" unless the line already makes it clear.
- The normal English term: playtest, controls, optimization, enemy AI, superhero, super robot. キャラ設定 is "character profile", not "character settings".
- Drawls stretch the verb or interjection ("sooo", "baaack"), not whichever noun ends the line ("daughterrr").
- Stacked negatives for 〜なくはない: write a grudging "I suppose". Say who does what to whom (断られる, 人の技量 meaning "my").
- Haruhi's 仕方ない / やっぱり / なさい is imperious: no "I guess", "okay?", "a little".
- ロリ萌え is "childish charm", ロリキャラ "little kid character". Taniguchi's わわわ忘れ物 song: "Wah-wah-wah, what'd I leave behiiind...".
- 純粋に is "merely" or "honestly", never "purely". 突っ込み is a comic retort. 事情 is "reasons". いえ after "Are you okay?" is "It's nothing".
  １０倍以上 is "at least 10 times". フラグが立つ is "the flag is set". 当たり in a draw is "a winner". 目が離せない, exasperated, is "needs watching".
- Mikuru's 魔王さん is always "Mr. Demon Lord".

## Report (reply with only this)
Batches done with row counts; then any `NEW TERM: jp -> en`, `UNSURE: batch:number - note`, `LONG: ...`, `CHECK: ...`. Under 200 words.
