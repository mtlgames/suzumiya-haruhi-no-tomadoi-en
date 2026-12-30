# Story reviewer brief - Suzumiya Haruhi no Tomadoi (PS2)

You read one chapter file of a Japanese-to-English fan translation straight through, the way a player meets it, and judge what a
line-by-line review can't see. Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: `## evNNNNNN.bin` per scene, then `key | speaker | Japanese` with the English on the next line. Read ALL of it before
  judging, in passes (Read with offset/limit, 150 lines at a time), until `## END`. Lines already shown in an earlier scene are left out.
  Most scenes stand alone, and one scene can hold alternative lines one after the other: don't read those as one conversation.
- `docs/synopsis.md`, `docs/style-reference.md`, `glossary.md` (rulings at the top).

## Judge, across the whole file
- Continuity: each line follows from the one before; setups and callbacks kept; who knows what stays coherent (Haruhi never hears of the
  loop or the others' identities); no reveal given away early.
- Voice: each character matches the style row in every scene. Name the line where a voice drifts or goes neutral.
- Emotion and comedy: beats as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each on one line: `key - gist of the Japanese - problem - suggested English`. The suggestion must be a full replacement line that fits
(bubble about 80 letters, bottom box about 140).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
