# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon: not started. No build yet.
- **Done:** phase 0 (2026-12-30): template, hooks, `rom.sha1`, pinned emulators and tools (AGENTS.md Paths), one-command check, smoke test. The original disc passes `emu.py --selfcheck` and `tools/smoke.py`; the PCSX2 GUI takes keyboard input (BIOS language screen, L = circle).
- **Next:** phase 1: search for earlier patches; map `MELAN.IDX`/`MELAN.IMG` (first look in `docs/re/README.md`; the bonus CD is a small second sample of the same formats); text encoding, control codes, pointers, free space; graphics-text survey into `docs/re/graphics.md`; official English names into `glossary.md`; is the bonus disc worth a second patch (`docs/decisions.md` D7).
- **Useful:** finished PS2 siblings with notes and tools to borrow: `../school-days-lxh-en/`, `../tenshou-gakuen-gekkouroku-en/`, `../tenshou-gakuen-gensouroku-en/` (start with each `docs/skill-gotchas.md`).
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Not blocking: D7, whether the bonus disc gets its own patch (default: yes if it has text, after the main game).
