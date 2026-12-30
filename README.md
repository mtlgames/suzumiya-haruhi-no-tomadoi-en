# Suzumiya Haruhi no Tomadoi English translation

Unofficial English fan translation of **Suzumiya Haruhi no Tomadoi** (涼宮ハルヒの戸惑, PlayStation 2, Banpresto, 2008):
the source text and tools that build the patch.

**Work in progress: there is no patch to download yet.** When there is one, it will be under
[Releases](../../releases). This repository holds no game data you can play; you need your own dump of the Japanese
game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, system messages | Not started |
| Title screen, graphics with text | Not started |
| Credits | Not started |

Progress: [docs/status.md](docs/status.md).

## Base disc

`Suzumiya Haruhi no Tomadoi (Japan).iso`, serial SLPS-25822:

- **Size:** 2,991,357,952 bytes
- **CRC32:** `313E80A8`
- **MD5:** `b45eade660af25e5b75c5a6dd793070b`
- **SHA-1:** `980132b122159fd663d2ff6d5f6a05724c03bf70`

## What's here

| Path | What it is |
|---|---|
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python tools for rebuilding the DVD, checks and emulator tests. |
| `tests/` | pytest suite including a full DVD rebuild that requires the original dump. |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Check your dump

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/suzumiya-haruhi-no-tomadoi-en
cd suzumiya-haruhi-no-tomadoi-en
# copy your dump to: rom/Suzumiya Haruhi no Tomadoi (Japan).iso
python -X utf8 tools/check_rom.py                      # "rom ok" when it matches rom.sha1
python -X utf8 tools/check.py                          # quick tests (requires pytest)
```

## Rebuild the original DVD

On Windows, install mkps2iso v1.1.1 under `tools/mkps2iso/mkps2iso-1.1.1-win64/` as described in [AGENTS.md](AGENTS.md).
Allow 6 GB of temporary space in addition to the original and any existing build.

```sh
python -X utf8 tools/build.py --identity
```

This checks the dump, extracts the DVD, rebuilds the MELAN archives and verifies the new DVD against `rom.sha1`
before saving it as `build/haruhi_identity.iso`. It contains the original Japanese game.
Run `python -X utf8 -m pytest -q tests/test_build.py` for the same rebuild with archive tests and coverage counts.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. Any original Japanese text quoted here belongs to its rights holders and is
included only so the translation can be checked against it. Suzumiya Haruhi no Tomadoi is (c) its publisher and
licensors; this project is not affiliated with them. Do not share patched discs.

The translation is made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
