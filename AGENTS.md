# Suzumiya Haruhi no Tomadoi (PS2, SLPS-25822) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md and `references/platform-ps2.md` before ROM, text or QA work. `python -X utf8 tools/skill.py <script> ARGS` runs one of its scripts from any shell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py --identity`  -> build/haruhi_identity.iso (checks input and output against `rom.sha1`)
- Marker:   `python -X utf8 tools/marker.py` -> build/haruhi_marker.iso (Pillow). Tour and width check in `docs/re/marker.md`.
- English:  `python -X utf8 tools/english.py` -> build/haruhi_en.iso (`--count`: tile budget only; `--check`: is the DVD current, and nothing else changed). Text, boxes and fallbacks: `docs/re/vwf.md`.
- Text:     `python -X utf8 tools/batches.py` (its head lists the commands: `find`, `fix`, `lint`, `fit`, `chapters`). Long work captions: `tools/worklong.py --write` after editing `docs/titles.tsv` or `docs/names.tsv`.
- Pictures: `python -X utf8 tools/gfx.py` (recipes `gfx/*.json`), tutorial screenshots `tools/tutorial.py`.
- Check:    `python -X utf8 tools/check.py`  (`--translated`: pictures and story pass too; `--dvd`: the built English DVD too; pre-commit suite except slow DVD rebuild; fresh clone: `git config core.hooksPath tools/hooks`). Full identity test: `python -X utf8 -m pytest -q tests/test_build.py`
- Smoke:    `python -X utf8 tools/smoke.py build/haruhi_identity.iso`  (no argument: the original disc)
- Debug:    `python -X utf8 tools/debug/regen.py [ISO] [--jobs 4] [--resume]`  (warps/states in `work/states/`, save editor `tools/debug/save.py`, string viewer `tools/debug/viewer.lua`; notes `docs/re/debug.md`; never ask the user for a save or to play somewhere)
- Release:  `python -X utf8 tools/release.py --version X.Y`  (planned, phase 9; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py`  (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original: `rom/Suzumiya Haruhi no Tomadoi (Japan).iso` (gitignored DVD image, 2,991,357,952 bytes; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`; all hashes: `tools/hash_rom.py FILE`).
- Bonus disc: `rom/Suzumiya Haruhi no Tomadoi - Uchuu-hatsu! ... .bin/.cue` (gitignored PS2 CD, SLPM-68020, same engine). Scope: `docs/decisions.md` D7.
- Emulators, this repo's own copies (gitignored; refetch with `tools/skill.py fetch_emu.py <name> --version <tag>`): `tools/pcsx2-headless/` qa-3 (agent-qa 485b7e68; all automated runs), `tools/pcsx2/` v2.8.2 (playing, Qt debugger; make it portable: empty `portable.ini` beside the exe, `tools/emu-config/PCSX2.ini` into `inis/`), BIOS `tools/bios/ps2-0230j-20080220.bin` (`ps2-bios`).
- Tools, same way: `tools/mkps2iso/` v1.1.1 (DVD), `tools/mkpsxiso/` v2.30 (bonus CD), `tools/armips/` v0.11.0, `tools/xdelta3/` v3.1.0.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (restore missing JSON with `python -X utf8 tools/extract.py`, format in `docs/re/extraction.md`). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: use the plugin's types (`translate-retro-game:translator`, `reviewer`, `visual-qa`, `playtester`, `graphics`), never general-purpose. Independent reviews: the review agent in `docs/decisions.md` D8.
- The user's decisions, with reasons: `docs/decisions.md`. Read it before asking anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Reproduce in the emulator, fix, commit with `Fixes #N`, update `docs/status.md`.
- `emu.py` runs queue for machine-wide slots shared with other repos: run them in the background, don't raise `EMU_SLOTS`, never pipe `emu.py` (redirect to a file).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
