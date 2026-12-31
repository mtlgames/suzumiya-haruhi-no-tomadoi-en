# Skill gotchas

- `references/pipeline.md` §Identity build — zlib header `78 DA` can mean level 7, 8 or 9. A 50-file sample matched level 9 here, but only level 8 reproduced `worktbl/wtmain.bin` byte for byte.
- `references/pipeline.md` §Extract — An end pointer can target a four-glyph trailer, followed by zero pointer padding. Compare with all terminator positions before counting aliases. Here two scenes also omit the usual 16-byte alignment inside the BIN.
- `references/pipeline.md` §Extract — Scan the unpacked siblings of known pools. The RPG credits and battle messages live in different nested BIN branches, and tutorial text resumes after a TIM2 member.
- `references/platform-ps2.md` — A larger BIN can leave an asynchronous loader waiting forever even when the ISO and all pointers are valid. The SRPG system bank has a private 32 KiB allocation used for both the heap request and the load limit.
- `references/pipeline.md` §Marker — Check for lengths stored after a fixed array as well as in each record. RPG target substitutions copy the count from a separate u16 table after the ten names.
- `references/platform-ps2.md` — For a BIOS save-title check, boot a standalone EE ELF that calls LoadExecPS2 on rom0:OSDSYS with Browser. A blank ISO goes to the disc error screen. Pass native absolute paths for the headless output and card.
- `references/pipeline.md` §Marker — A SetString hit can be voice-only text placed offscreen. Check the scripted position as well as the speaker and keep the timed waits when bringing it onscreen.
- `references/platform-ps2.md` — Text centered too far left after a VWF: the letter count may be taken once, when the text table is loaded, and read by many screens later. Log the text-creation call with its return address, then patch the one counter to return the real width in native glyphs.
