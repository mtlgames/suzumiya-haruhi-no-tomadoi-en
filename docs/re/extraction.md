# Japanese script

Run `python -X utf8 tools/extract.py` to restore missing files in `script/`. Existing files are left alone. For a fresh comparison use `--out work/fresh`. The target field defaults to `en` and can be selected with `--lang`.

## Record format

Each JSON file mirrors one MELAN path (or the loose ELF), with `.json` appended. Empty event pools have an empty array. Keep every physical copy, including repeated credits and both sets of work menus. Translation memory can share an initial translation across copies with an override per ID.

- `id` joins the path, dotted BIN indices and original hexadecimal byte offset. `bank` and `offset` give the same location numerically. Unpack Packed layers before indexing. ELF offsets are file offsets, VA = offset + 0xFFF80.
- `ptr` gives the sibling index of the pointer table and the byte offset of the u32 entry inside it. Its value is relative to the start of the text bank. When absent, the string lives in a fixed slot. `max` is the original byte extent including the terminator and any fixed-slot zero padding. Measure pixel limits separately in phase 5.
- `jp` excludes the final terminator. Encode with `tables(disc)[row["charset"]].encode(row["jp"] + "{end}")`, then zero-pad fixed slots. Preserve fullwidth spaces. The two glyph tables come from the disc and the 40 verified extra glyphs. The SJIS mini-table covers the original memory card title only.
- `{br}` = 0x8001 (28,562 instances). `{target}` = 0x8008 (six RPG attack messages). Verify its substitution in game before reordering it. No extracted line uses the engine's 0x8004.
- `box` is a provisional group for measurement. For events, `pc` points into the corresponding command bank. Dialogue has raw `flags` and a speaker hint. Choice commands have a `choice` index. Some speaker IDs depend on the minigame.
- `uv` points to the first 20-byte SpriteDesc in the same bank. Rebuild these from the new text, including both copies. `length_at` points to the stored glyph count where present. Verify capacity before writing.
- Of 44,026 slots, 41,019 start as `todo`. The 3,007 `data` slots are 2,386 blank layout slots, 149 developer test strings, 265 reserved tutorial slots or width rulers and 207 fields in dummy work records. Review these assumptions on the marker build. Their Japanese remains available.

## Evidence

`python -X utf8 -m pytest -q tests/test_extract.py` verifies the original DVD SHA-1 and checks 2,838 JSON files, 2,116,156 bytes of slots, 38,576 string pointers, and the workwin2 sprite arrays. See [the inventory](text-and-fonts.md) for each layout. No unknown byte escapes remain.

1. Compare all u32 pointer arrays with the boundaries found independently from 0x8000. Some pools include an extra pointer to four 0x00FF words. Event banks pad the marker and the pointer table separately to 16 bytes, except ev020149 and ev999998. No interior pointers or unclaimed text bytes remain. Rebuild each slot including padding and compare to the source.
2. Walk event bytecode to 0xFFFF. All 28,840 main event strings have exactly one use, 28,648 from opcode 0 and 192 from 0x18. Another 468 lines belong to embedded SRPG events. Opcode 0x35 does not require a separate string pool.
3. Independently enumerate aligned 0x8000 words across ELF and unpacked data leaves. The test accounts for 44,025 custom-encoded strings plus the separate SJIS title. Remaining matches are in instructions, numeric tables, sprite records, event commands, effects and headers. See `check_terminators` for the exceptions and counts. Sound, movies and TIM2 are outside this terminator check.
4. The slower discovery scan `python -X utf8 tools/text_scan.py > work/text_scan.tsv` searches all leaves unmasked for kana, mixed strings and names in both charsets. Hits include false positives in audiovisual streams and numeric tables. This scan exposed the RPG attacks and tutorial banks omitted by the first inventory.

The tests cover stored strings on this pressing. They cannot establish visibility, measure widths, detect every string assembled by code or identify Japanese drawn in textures or video. Use the marker tour and [graphics survey](graphics.md) for those checks.
