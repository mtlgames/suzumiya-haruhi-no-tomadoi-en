# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/LiberationMono-Bold.ttf` | [Liberation Fonts 2.1.5](https://github.com/liberationfonts/liberation-fonts), from the local yuugen-gaisha-chikyuu-boueitai-en font collection | SIL OFL 1.1, see [license](../fonts/Liberation-LICENSE.txt) | yes | Latin pairs, including the small worktable and retro RPG fonts | unmodified TTF, rasterized at build time |
| `fonts/LiberationSans-Bold.ttf` | same release | SIL OFL 1.1, same licence file | yes | proportional English in the event boxes, see [vwf.md](re/vwf.md) | unmodified TTF, rasterized at build time |
| `fonts/BarlowCondensed-Bold.ttf` | [Barlow](https://github.com/jpt/barlow), from the sibling repo tenshou-gakuen-gekkouroku-en | SIL OFL 1.1, see [license](../fonts/BarlowCondensed-OFL.txt) | yes | lettering in the redrawn pictures (`tools/gfx.py`) | unmodified TTF, rasterized at build time |
| `fonts/PatrickHand-Regular.ttf` | [Patrick Hand](https://github.com/google/fonts/tree/main/ofl/patrickhand), Google Fonts | SIL OFL 1.1, see [license](../fonts/PatrickHand-OFL.txt) | yes | chalk handwriting on the work table's blackboard | unmodified TTF, rasterized at build time |
| `fonts/PT_Serif-Web-Bold.ttf` | [PT Serif](http://www.paratype.com/public), from the same sibling repo | SIL OFL 1.1, see [license](../fonts/PT_Serif-OFL.txt) | yes | serif lettering in the redrawn pictures | unmodified TTF, rasterized at build time |

The marker build needs Pillow with FreeType. Each character gets 9 pixels in the main atlas or 8 in the worktable atlas, including a blank right column. The renderer and palettes stay native. See [the engine notes](re/marker.md).
