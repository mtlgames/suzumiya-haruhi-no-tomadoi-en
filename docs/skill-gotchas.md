# Skill gotchas

- `references/pipeline.md` §Identity build — zlib header `78 DA` can mean level 7, 8 or 9. A 50-file sample matched level 9 here, but only level 8 reproduced `worktbl/wtmain.bin` byte for byte.
- `references/pipeline.md` §Extract — An end pointer can target a four-glyph trailer, followed by zero pointer padding. Compare with all terminator positions before counting aliases. Here two scenes also omit the usual 16-byte alignment inside the BIN.
- `references/pipeline.md` §Extract — Scan the unpacked siblings of known pools. The RPG credits and battle messages live in different nested BIN branches, and tutorial text resumes after a TIM2 member.
