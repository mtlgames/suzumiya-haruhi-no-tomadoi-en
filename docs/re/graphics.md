# Graphics-text survey (Phase 1)

All TIM2 textures across `MELAN.IMG` (excluding audio/video/fonts/plain backgrounds/character busts) were extracted, deduplicated by pixel hash (1,173 TIM2 instances -> 848 unique), and visually surveyed on contact sheets. Per `docs/decisions.md` D5, all Japanese graphics text is in scope (including title logos if an official/clean English version is drawn; keep the original Japanese logo only if needed).

## TIM2 container notes — verified
- Standard Sony **TIM2** (`TIM2`, v4, `fmt=0` header at `0x10` or `fmt=1` header at `0x80`).
- Pixel formats observed: `4bpp` (`img_type=4`), `8bpp` (`img_type=5`, CSM1 swizzled CLUTs when `clut_type & 0x80 == 0`), `32bpp` (`img_type=3`, PS2 alpha `0..128`).
- **Multi-CLUT sprite atlases (critical finding):** `sprite/*.sgs` and many UI `.bin` files store `N` 256-color CLUTs back-to-back (`clut_sz = N * 1024`), paired with a companion layout blob (`part[1]`): `uint32 count` followed by `count × 12-byte` records `(u16 u, u16 v, u16 w, u16 h, u16 clut_idx, u16 pad)`. CLUT 0 is often a black silhouette/shadow mask, so rendering with CLUT 0 alone hides the art; compositing per-rect with `clut_idx` renders every sprite accurately.
- **Cell table inside the picture (63 of 155 pictures with cells):** the extended header, 48 bytes into the picture header, starts `BUV\0`, `uint32 count`, then `count × 12-byte` records `u, v, w, h, palette`. It wins over any companion blob. 16-colour pictures count palettes in steps of 4 (`tools/tim2.py own_rects`). Mostly the raising sim, board game, gallery and options.

## Graphics-text inventory (main disc `SLPS-25822`)

Redrawn by recipes, `gfx/*.json` (format: head of `tools/gfx.py`); every picture and what stays Japanese with the reason: `gfx/rows.tsv`; `python -X utf8 tools/gfx.py check`.

| Group | Archive path(s) | Unique TIM2s w/ JP | Description of Japanese graphics text | Status |
|---|---|---:|---|---|
| **Title & Bumper** | `title/bumper.bin[1]` | 1 | Opening Haruhi fiction disclaimer card (vertical Japanese text) | done |
| **Title Screens** | `title/title_{haruhi,mikuru,nagato,koizumi,turuya,taniguchi,asakura}.bin[0],[2]` | 8 | Menu atlas `[0]` (`はじめから / つづきから / ロード / ギャラリー / オプション`, copyright) + 7 character title cards `[2]` (`涼宮ハルヒの戸惑` logo) | done |
| **Options & Init** | `title/optiontex.bin[0]`, `title/initwin.bin[0]`, `title/progconf.bin[0]` | 3 | Options labels (`オプション`, `セリフスピード`, volumes, sound, progressive), reset confirmation, progressive-scan confirmation | done |
| **Gallery** | `title/gallery.dat[0,1,2,19,20,21]` | 6 | `ギャラリー`, `クリアゲーム`, `ムービー`, `アルバム`, `収集率`, minigame titles, character names, button guide | done |
| **Event HUD & RPG Plates** | `event/evsys.dat[2][0]` | 1 | RPG character nameplates (`戦士キョン`, `超勇者ハルヒ`, `魔法使いみくる`, `盗賊長門`, `吟遊詩人古泉`, `キング鶴屋さん`, `魔王コンピ研部長`, `キョンの妹姫`) | done |
| **Eyecatch / Interval** | `eyecatch/ec_data.bin.gzx[0],[1]` | 2 | `第○週 ○曜日`, logo banner, interval menu buttons (`SOS団メンバーの気になるステータス`, `完成予想パネル一覧`, `オプション`, `先へ進む`, `進捗確認`, `ロード`, `セーブ`) | done |
| **Memory Card** | `memorycard/mc_dialog.bin[0]`, `memorycard/mc_screen.bin.gzx[0]` | 2 | Dialog buttons (`確認 / はい / いいえ`) and save/load screen (`ロード / セーブ / ページ / 決定 / 戻る`) | done |
| **Status & Mood** | `ev_data/ev_status.bin[0]`, `ev_data/mood.bin[0..9,12][0]` | 11 | Status screen (`SOS団メンバーの気になるステータス`, `うつ/ふつう/なんだか気になる/やる気`), 10 room-mood banners (`いつもの日常`, `リラックス`, `憂鬱`, `憤慨`, `ほのぼの`, `暴走`, `ラブラブ`, `動揺`, etc.), `作業中 / よそ見` | done |
| **Result Popups (Panel)** | `panel/01_attend.bin` .. `07_complete.bin` | 7 | `気になる度UP!/DOWN!`, character names, `やる気UP!`, `作業の進捗`, `場の空気補正`, dense task/entry/completion label atlases (`05_task`, `06_entry`, `07_complete`) | done |
| **Weekly Result** | `result/rsltmain.bin[4,6,8,10]`, `rsltpanel.bin[0]`, `rsltprog.bin[0]` | 6 | Weekly report labels, character names, day/time headers, preview panel names, rating stamps (`エクセレント!`, `がんばって!`, `ハイクオリティ!`, `出来てきた`, `あと少し!`) | done |
| **Worktable (Chalkboard)** | `worktbl/wtmain.bin[0,4,6,8,10,12,14,16,18,22,24,26,28,32,34,36,38]`, `worktbl/wttsklst.bin[0,2,4,6,8,14,16]`, `worktbl/ynwin.bin[0]` | 25 | Blackboard chalk labels (`担当:`, character names, task chalk cards, `変更 / かきこみ`, week/day bar, captions, `消費覚悟`, `☆やる気の変換☆`), task list sidebar & category icons (`コマンド選択`, `期待できる効果`, `予測される結果`), `作業の変更を終了しますか？ はい/いいえ` | done |
| **Event Sprites** | `sprite/sprite00100.sgs`, `sprite10000..10500.sgs`, `sprite10900.sgs`, `sprite12000..12500.sgs`, `sprite15000..15100.sgs`, `sprite20200..20300.sgs` | 15 | Time/day banners (`朝(教室)`, `放課後`, `登校/下校`), `タスクGET!` banners, help overlay (`sprite10900`), category lists, `作業の進捗/やる気UP!`, RPG `はい/いいえ` choice boxes (`15000/15100`), RPG status overlays | done |
| **Tutorials** | `tutorial/00000.tm2` .. `00139.tm2` | 140 | Full-screen `640×448` tutorial screenshots of Japanese UI with red callout boxes (the game's own screens at 9/16 size in a blue frame). Taken again from the English build: `tools/tutorial.py`, `gfx/tutorial/*.tsv`, how: `docs/tutorial-shots-brief.md` | done |
| **Minigame Common** | `minigame/common/str_sprite.tm2` | 1 | `チョウ / 超` cut-in lettering | done |
| **Minigame: Board** | `minigame/board/board_bt[_b].dat[1]`, `board_place[_b].dat[0,1,2,5,8]`, `board_result[_b].dat[0]` | 14 | Good & Bad versions of `北高のふしぎ発見！` title, character names, board spaces, roulette/trump UI, result screen | done |
| **Minigame: Card** | `minigame/card/title_good\|bad.bin[0]`, `battle_reg_good\|bad.zlb[3,4,5,6,7,8,17]` | 14 | Good & Bad `SOS団カードバトル ぶらりパニック` titles, HUD, card descriptions/names, deck select (`カードデッキ選択`) | done |
| **Minigame: LSLG** | `minigame/lslg/title.bin[1]`, `lslg.bin[0,1,2,5,7]` | 6 | `SOS団がおくる最高にして至高のラブストーリー` title, profile entry, weekly schedule, status/affection labels, button prompts | done |
| **Minigame: PSLG** | `minigame/pslg/good\|bad/pslg_title00..02.bin[1]`, `pslg_data.bin` / `pslg_data0..2.bin` UI/nameplate TIM2s | ~36 | Good & Bad `ハルヒ/ミクル/ユキといっしょ` titles, stats, commands, education policy, schedule/allowance prompts, speaker nameplates | done |
| **Minigame: RPG** | `minigame/rpg/good\|bad.bin[2][0][0]`, `[3][1][0]` | 4 | Good & Bad RPG nameplates and battle command menus (`たたかう / 魔法 / 必殺 / ぼうぎょ / 逃げる`) | done |
| **Minigame: SRPG** | `minigame/srpg/good\|bad/srpg_title*`, `srpg_maptitle*`, `srpg_btl_sprt.tm2.gzx`, `srpg_sys.bin[0]` | 10 | Good & Bad `スーパーSOS大戦 / スーパーSOS無双` titles, stage title cards (`最終話 朝倉涼子の野望`, `第二話 ...`), battle HUD & menus | done |
| **Missed by the first survey** | `gfx/rows.tsv` 0378-0423: `effect/efvtex00.bnk[1..3]`, `effect/adv_eff.bnk[0]` (event banners, pop-ups), `srpg_systex.bin`, `srpg_gameover`, `board_cs*.dat`, `board_result.tm2`, `sprite11000 / 20400 / 20500 / 21000`, `evg/9xxxxx.bin[1]` (title cards, epilogues), plus Card Battle clear CGs `evg/300400.bin[1]` / `battle_reg_good.zlb[18]` (0422) and `evg/300410.bin[1]` / `battle_reg_good.zlb[19]` (0423) | 46 | Found by viewing all 1,723 TIM2s not listed above plus playtest album sweep; 16 of them are drafts or never loaded and stay Japanese | done |

## Full-motion videos (`zz_movie/`) — verified
- Main disc: `op_640_448.pss` (86.61 MiB), `op_640_448_mono.pss` (86.61 MiB), `ed_640_448.pss` (50.78 MiB), `ed_640_448_mono.pss` (50.78 MiB). Standard PS2 MPEG-2 Program Stream (`00 00 01 BA`). Stereo + mono variants exist for both OP and ED. Looked through at a frame every 2 s (2026-12-31): the TV anime's creditless opening (*Bouken Desho Desho?*) and ending (*Hare Hare Yukai*), songs without spoken lines, so nothing to subtitle. Japanese inside the footage: the anime's own title logo (OP, about 0:12-0:17), Nagato's screen "YUKI.N> また図書館に" (OP, about 0:42), a chalkboard (ED, about 0:50). It stays: it is broadcast footage, not the game's titles, menus, banners or cards (D5), and changing it means re-encoding the video. Open question for the user in `docs/status.md`.
- Bonus disc (D7, post-main): `SH_Final_30fps_00_warui.pss` (41.03 MiB), `pv.pss` (179.77 MiB), plus `odisk/sys.bin[0]` (menu atlas) and section title cards in `odisk/lib.bin`.
