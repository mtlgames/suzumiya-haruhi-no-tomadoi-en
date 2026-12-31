# Suzumiya Haruhi no Tomadoi English translation

Unofficial English fan translation of **Suzumiya Haruhi no Tomadoi** (涼宮ハルヒの戸惑, PlayStation 2, `SLPS-25822`,
Banpresto, 2008): the source text, redrawn graphics, assembly hooks, and tools that build the patch.

The patch is distributed as an `xdelta3` diff under [Releases](../../releases). This repository holds no game data
you can play; you need your own dump of the Japanese DVD.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue, narration, choices, speech bubbles | Translated (all 39,690 in-scope strings across 2,838 files; proportional VWF font) |
| Menus, worktable chalkboard, weekly results, save/load, system dialogs | Translated (including PS2 BIOS memory card save title; saves work both ways with the Japanese disc) |
| All 6 minigames (Good & Bad variants: RPG, Retro RPG, Strategy RPG, Raising Sim, Love Sim, Board Game, Card Game) | Translated (dialogue, battle messages, menus, HUDs, cards, and graphics) |
| Title screens, opening disclaimer, banners, popups, tutorial screenshots | Translated (349 redrawn TIM2 graphics, including all 140 tutorial screenshots retaken from the English build) |
| Name entry (Love Sim profile) | Translated (English preset names and profile fields) |
| Staff roll & minigame credits | Translated |
| Voice acting & opening/ending anime videos | Original Japanese audio and broadcast OP/ED videos (*Bouken Desho Desho?* / *Hare Hare Yukai*) kept untouched |

Progress: [docs/status.md](docs/status.md).

## Base disc

`Suzumiya Haruhi no Tomadoi (Japan).iso`, serial `SLPS-25822` (Redump DVD-5):

- **Size:** 2,991,357,952 bytes
- **CRC32:** `313E80A8`
- **MD5:** `b45eade660af25e5b75c5a6dd793070b`
- **SHA-1:** `980132b122159fd663d2ff6d5f6a05724c03bf70`

## How to patch and play

1. Apply the `.xdelta` patch from the release zip to your clean Japanese ISO using **Delta Patcher** or `xdelta3`:
   ```sh
   xdelta3 -d -s "Suzumiya Haruhi no Tomadoi (Japan).iso" SuzumiyaHaruhiNoTomadoi_EN_v1.0.xdelta haruhi_en.iso
   ```
2. **Cold boot required:** Always start the patched ISO from a cold boot. Never load emulator savestates made on the
   Japanese disc or an older patch version, as savestates hold old executable code and graphics memory.
3. **Memory card saves:** In-game saves (`BISLPS-25822HARUHI`) are compatible in both directions between the Japanese
   original and the English patch.
4. **Tested in:** PCSX2 (v2.8.2 and headless QA builds) with a Japanese PS2 BIOS and default settings (no cheats,
   PNACH patches, or texture packs). All changes live inside the rebuilt ISO for clean emulator and real-hardware
   (OPL) play.

## Known issues

- Haruhi's character-art armband (`団長` / `超勇者`) and the circular `SOS団` decorative emblem keep their original art.
- The creditless anime opening and ending FMVs keep their original broadcast video (including the anime title logo and
  brief background text).
- This patch targets the main game DVD (`SLPS-25822`) only; the limited-edition bonus CD (`SLPM-68020`, art gallery
  and promo videos with no dialogue) is not included.

## What's here

| Path | What it is |
|---|---|
| `glossary.md` | Binding names, terms and style rules. |
| `script/` | Extracted and translated JSON script files (39,690 in-scope strings across 2,838 files). |
| `gfx/` | Recipes for all 349 redrawn TIM2 graphics and 140 tutorial screenshots (`gfx/rows.tsv`). |
| `fonts/` | SIL OFL 1.1 fonts used at build time (details in `docs/fonts.md`). |
| `tools/` | Python tools and MIPS R5900 VWF assembly (`tools/asm/vwf.asm`) for building, checking, and releasing the DVD. |
| `tests/` | pytest suite covering archive roundtrip, extraction, ELF write bounds, and full DVD identity rebuild. |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Building from source

Needs Python 3.12+, Pillow, NumPy, pytest, `mkps2iso` v1.1.1, `armips` v0.11.0, `xdelta3` v3.1.0 (see [AGENTS.md](AGENTS.md)),
and your own dump of the Japanese DVD. Allow ~6 GB of temporary space while rebuilding the ISO.

```sh
git clone https://github.com/mtlgames/suzumiya-haruhi-no-tomadoi-en
cd suzumiya-haruhi-no-tomadoi-en
# copy your dump to: rom/Suzumiya Haruhi no Tomadoi (Japan).iso
python -X utf8 tools/check_rom.py                      # "rom ok" when it matches rom.sha1
python -X utf8 tools/check.py --translated             # unit tests, text lint, graphics, story pass
python -X utf8 tools/english.py                        # build build/haruhi_en.iso
python -X utf8 tools/release.py --version 1.0          # full release gate + xdelta3 patch + zip
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. Fonts are redistributed under the SIL Open Font License 1.1 (see
[docs/fonts.md](docs/fonts.md)). Any original Japanese text quoted here belongs to its rights holders and is included
only so the translation can be checked against it. Suzumiya Haruhi no Tomadoi is © Nagaru Tanigawa, Noizi Ito /
SOS Brigade / © 2008 Banpresto; this project is not affiliated with them. Do not share pre-patched discs.

This translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google).
Corrections are very welcome.
