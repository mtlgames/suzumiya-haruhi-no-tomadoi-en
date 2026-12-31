# Suzumiya Haruhi no Tomadoi (PS2) — English Translation Patch v{VERSION}

Unofficial English fan translation of **Suzumiya Haruhi no Tomadoi** (涼宮ハルヒの戸惑, PlayStation 2, `SLPS-25822`,
Banpresto, 2008). This archive contains only the `xdelta3` patch and this README; no game data or pre-patched ISOs
are included.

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

## Base disc and patched image hashes

Verify your unmodified Japanese DVD ISO before patching:

- **Base dump (`Suzumiya Haruhi no Tomadoi (Japan).iso`, `SLPS-25822`, DVD-5):**
  - {BASE}
  - MD5: `b45eade660af25e5b75c5a6dd793070b`
- **Patched ISO (`haruhi_en.iso`):**
  - {PATCHED}

## How to patch

Use **Delta Patcher** (GUI, Windows/macOS/Linux) or the `xdelta3` command-line tool:

```sh
xdelta3 -d -s "Suzumiya Haruhi no Tomadoi (Japan).iso" SuzumiyaHaruhiNoTomadoi_EN_v{VERSION}.xdelta haruhi_en.iso
```

## Playing and save compatibility

- **Cold boot required:** Always start the patched ISO from a cold boot. Never load emulator savestates made on the
  Japanese disc or an older patch version, as savestates hold old executable code and graphics memory.
- **Memory card saves:** In-game memory card saves (`BISLPS-25822HARUHI`) are compatible in both directions between
  the Japanese original and the English patch without corruption warnings.
- **Tested in:** PCSX2 (v2.8.2 and headless QA builds) with a Japanese PS2 BIOS and default settings (no cheats,
  PNACH patches, or texture packs). All patch changes live inside the rebuilt ISO for clean emulator and real-hardware
  (OPL) compatibility.

## Known issues

- Haruhi's character-art armband (`団長` / `超勇者`) and the circular `SOS団` decorative emblem keep their original art.
- The creditless anime opening and ending FMVs keep their original broadcast video (including the anime title logo and
  brief background text).
- This patch targets the main game DVD (`SLPS-25822`) only; the limited-edition bonus CD (`SLPM-68020`, art gallery
  and promo videos with no dialogue) is not included.
- Report any bugs, typos, overflow, or freezes at: https://github.com/mtlgames/suzumiya-haruhi-no-tomadoi-en/issues

## Credits & licence

- Project repository & source: https://github.com/mtlgames/suzumiya-haruhi-no-tomadoi-en
- Fonts (all SIL Open Font License 1.1): Liberation Sans Bold, Liberation Mono Bold, Barlow Condensed Bold,
  Patrick Hand Regular, PT Serif Bold.
- Tools and English translation: MIT Licence.
- **Suzumiya Haruhi no Tomadoi** is © Nagaru Tanigawa, Noizi Ito / SOS Brigade / © 2008 Banpresto.
  This is an unofficial fan translation with no affiliation with the rights holders. Do not distribute pre-patched ISOs.
- Made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google).
