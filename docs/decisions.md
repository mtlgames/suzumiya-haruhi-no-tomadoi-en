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
