# Translation reviewer brief - Suzumiya Haruhi no Tomadoi (PS2)

You review part of a Japanese-to-English fan translation. Read-only: no edits, no git, no subagents.
The check tool already enforced row numbers, encoding, width, glossary spellings and honorifics after names: judge translation quality.
Return the report as your final message.

## Inputs (paths in your dispatch)
- Pairs file: `bNNN:row speaker box| Japanese` with the English on the next line; `( ... )` rows are context. Read ALL of it in passes
  (Read with offset/limit, 120 lines at a time) until `## END - N rows`; state N in your report.
- `docs/style-reference.md` (voices), `glossary.md` (rulings at the top), `docs/synopsis.md` (who is who, reveals).

## Judge
- Accuracy: mistranslation, omission, addition, wrong subject or addressee, reversed meaning. Quote the Japanese and say what it means.
  Kyon's long similes and negations go wrong most often.
- Voice: against the style row. Nagato with contractions or feelings, Haruhi hedging, Koizumi casual, Mikuru without her stammer where the
  Japanese has it, Kyon turned hip.
- Not errors: `Nakato:` / `Koisumi:` and missing final periods in the retro RPG (its Japanese labels are broken on purpose), "Brigade Chief",
  and a line the Japanese itself cuts off.
- Jokes that died, abbreviated names or terms, phrases no one says in English, a sentence over two boxes that doesn't join.
- Consistency within the file: the same thing called two names.
- Boxes are small (bubble about 80 letters, bottom box about 140): a suggestion must fit.

## Report
### Issues
#### Critical (meaning reversed, wrong speaker, reveal given away)
#### Important (clear mistranslation, missing content that matters, voice flattened, joke dead)
#### Minor (style)
Each on one line: `bNNN:row - gist of the Japanese - problem - suggested English`. The suggestion must be a full replacement line.
### Assessment
Approved | Needs fixes - one sentence why.
