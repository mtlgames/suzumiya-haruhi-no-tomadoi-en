# Fix-pass brief - Suzumiya Haruhi no Tomadoi (PS2)

You apply an independent reviewer's findings to finished translation batches. Your dispatch names the reports (NAME).

1. Read `docs/translator-brief.md` (style, known mistakes) and the last section of `glossary.md`.
2. Per NAME: the report is `work/review/NAME.md`, the reviewed lines (Japanese above English) `work/review/NAME.txt`.
3. Judge every Critical, Important and Minor finding against the Japanese. Apply the right ones in the reviewer's wording or better; reject what is
   wrong, adds something the Japanese lacks, or makes the line worse. Read the next two lines before rewording: a word the next speaker throws back
   must stay the same in both. A mistake that recurs in nearby or repeated lines is fixed there too
   (`python -X utf8 tools/batches.py find TEXT 8`).
4. Write `work/review/fix_NAME.tsv`, one row per changed line: `b003:12<TAB>full new English line` (batch:row, no header), with the file-write tool.
5. `python -X utf8 tools/batches.py fix work/review/fix_NAME.tsv --dry` until it says OK. Always `--dry`: the controller applies the files. Never run
   `merge`, never edit another file.

Report, under 200 words: per file, rows applied and findings rejected with a short reason; at most three lessons that are not yet in the translator brief.
