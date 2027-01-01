# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D3, D5, D6, D8 and D9 are the owner's standing answers, given in the harness prompt. D4 is the skill's default; D7 was decided by the agent under D6.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-30 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-30 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-30 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-30 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first |
| D5 | 2026-12-30 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version |
| D6 | 2026-12-30 | Specs and plans | need approval, pre-approved | Pre-approved, every checkpoint; commit and push to main at each phase end. Never `gh release create`, never change repo visibility: the run ends at a built, verified release zip |
| D7 | 2026-12-30 | Bonus disc (SLPM-68020), supplied next to the game | main game only, both discs | Main game (SLPS-25822) is the project; every phase gate is about it. Phase 1 surveys the bonus disc too (same engine). If it has text worth translating, it becomes a second, separate patch after the main game is done; it never blocks a phase. Not asked: the owner can overrule |
| D8 | 2026-12-30 | Review agent | agent[:model[:effort]] | `codex`, run with the skill's `review_agent.py` / `vqa.py` |
| D9 | 2026-12-30 | Existing saves or savestates | - | None: build the debug tool |
| D10 | 2027-01-01 | `patchaudit.py --max-carry` (default 16 MB) vs 27.2 MB carried in v1.0 `.xdelta` (17.6 MB patch file) | strip tutorial screenshots, raise `--max-carry` to 32 MB | Raise `MAX_CARRY_MB = 32` in `tools/release.py` under D6. Per-file audit shows 0 bytes of original data carried verbatim (all 17,513 unchanged `MELAN.IMG` files are copied from the base DVD); the 27.2 MB is translation-authored output: 11.38 MB of 139 retaken English tutorial screenshots (`tutorial/*.tm2`), 7.08 MB across 6 Good+Bad minigames (scripts, redrawn UI, and 4 `Packed\0\0` zlib archives `battle_reg_good.zlb`, `rpg/good.bin`, `battle_reg_bad.zlb`, `btlfacename.bin.gzx`), 2.53 MB of 14 redrawn `evg/` cards/CGs, 1.64 MB of 2,519 translated `event/` scripts, 4.34 MB of redrawn title/worktable/sprite/font/menu TIM2s, and 0.20 MB `MELAN.IDX` |
| D11 | 2027-01-01 | Japanese left in v1.0 art and videos: Haruhi's armband, round SOS emblem, opening/ending videos | publish as is, redraw the art first, fix videos too | Publish as is; listed under known issues |
| D12 | 2027-01-01 | Publish v1.0 | - | The owner asked for it: repo public, GitHub release v1.0. Replaces D6's "never release, never change visibility" for v1.0 only; later releases need a new go-ahead |
