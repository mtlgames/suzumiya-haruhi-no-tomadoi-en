; Proportional English in the event text renderers (docs/re/vwf.md).
; Glyphs VWF_BASE..VWF_BASE+94 are the ASCII letters 0x20..0x7E, drawn at the left of their 18x22 cell.
; Everything else keeps the native 18px advance, so Japanese and two-letter tiles still work.
; tools/vwf.py passes ELF, WIDTHS (95 bytes) and VWF_BASE.
.ps2
.open ELF, 0x000FFF80

; EventMsg_Draw's 0x8004 branch prints four digits from a parameter no caller passes and no line uses.
; It becomes the home of the new code and table (0x1718E0..0x171A4F).
.org 0x001718E0
    b       0x00171A50
    nop

; a1 = pointer to the glyph code, a0 = native advance -> v1 = advance. Clobbers at, v0, a1.
glyph_width:
    lhu     a1, 0(a1)
    addiu   v0, a1, -VWF_BASE
    sltiu   at, v0, 95
    beqz    at, @@native
    lui     at, hi(advances)
    addu    at, at, v0
    jr      ra
    lbu     v1, lo(advances)(at)
@@native:
    jr      ra
    move    v1, a0

; EventMsg_Step, after the delay of one letter: English shows two letters per tick, as a Japanese
; letter carries about two English ones. Never steps over a control code. a1 = box.
reveal:
    lhu     v1, 0x1C(a1)
    lw      v0, 0x14(a1)
    addiu   v1, v1, 1
    sll     at, v1, 1
    addu    v0, v0, at
    lhu     v0, 0(v0)
    addiu   v0, v0, -VWF_BASE
    sltiu   v0, v0, 95
    addu    v1, v1, v0
    sh      v1, 0x1C(a1)
    jr      ra
    sh      zero, 0x1E(a1)

; FontObj text (love sim, raising sim, strategy): s5 text object, s4 glyph index, s7 drawn width or 0.
; v1 = native advance in and out.
object_width:
    lw      a1, 8(s5)
    sll     v0, s4, 1
    addu    a1, a1, v0
    lhu     a1, 0(a1)
    addiu   v0, a1, -VWF_BASE
    sltiu   at, v0, 95
    beqz    at, @@done
    lui     at, hi(advances)
    addu    at, at, v0
    lbu     a0, lo(advances)(at)
    lbu     v1, 0x1E(s5)            ; letter spacing
    beqz    s7, @@add
    addiu   v0, zero, 18
    beq     s7, v0, @@add
    nop
    mult    a0, s7                  ; scaled text scales its advance
    mflo    a0
    div     zero, a0, v0
    mflo    a0
@@add:
    addu    v1, v1, a0
@@done:
    jr      ra
    nop

advances:
    .incbin WIDTHS
save_title:
    .incbin TITLE
.if org() > 0x00171A50
    .error "VWF code runs into live code"
.endif

; EventMsg_Draw advance: s0 box, s1 font, s3 x, fp byte offset
.org 0x00171B64
    lw      a1, 0x14(s0)
    lhu     a0, 0x3A(s1)
    jal     glyph_width
    addu    a1, a1, fp
    addu    v1, s3, v1
    andi    s3, v1, 0xFFFF
    nop

; whole-text renderer (choices): s4 box, s0 font, s3 x, s1 byte offset
.org 0x00171E30
    lw      a1, 0x14(s4)
    lhu     a0, 0x3A(s0)
    jal     glyph_width
    addu    a1, a1, s1
    addu    v1, s3, v1
    andi    s3, v1, 0xFFFF

; string renderer without a box: s2 font, s1 x, fp pointer
.org 0x00172160
    lhu     a0, 0x3A(s2)
    jal     glyph_width
    move    a1, fp
    addu    s1, s1, v1

; FontObj text: s3 x
.org 0x001A6358
    jal     object_width
    lq      v1, 0xD0(sp)
    addiu   s4, s4, 1
    addiu   s1, s1, 1
    addu    s3, s3, v1
    nop

; EventMsg_Step
.org 0x0017178C
    j       reveal
    nop
    nop
    nop

; A line opening with a parenthesis is Kyon's thought: nobody's lips move.
.org 0x00173708
    addiu   v1, zero, VWF_BASE + 0x28 - 0x20

; Love sim, meeting places: four 16-byte names in the padding behind the code instead of a stack copy of four 8-byte ones.
.org 0x002C0320
place_names:
    .incbin PLACES
.org 0x0025E608
    lui     s1, hi(place_names)
    b       0x0025E628
    addiu   s1, s1, lo(place_names)
.org 0x0025E688
    nop
.org 0x0025E6BC
    addiu   s1, s1, 16

; Love sim, centered texts: the code counts glyphs and centers with x - glyphs * 9. Now it gets the width in 18px glyphs,
; rounded. The new code fills the two counting functions, 0x30 bytes each (own profile, character profile).
; a0 = text -> v0. Clobbers at, v1, a0, a1, t4..t7.
.org 0x002BD3D0
width_in_glyphs:
    move    t7, ra
    move    t6, a0
    ori     t4, zero, 0x8000
    j       add_widths
    addiu   t5, zero, 9
widths_added:
    addiu   v1, zero, 18
    div     zero, t5, v1
    jr      t7
    mflo    v0
.org 0x002839B0
    j       width_in_glyphs
    nop
add_widths:
    lhu     v0, 0(t6)
    beq     v0, t4, @@end
    move    a1, t6
    jal     glyph_width
    addiu   a0, zero, 18
    addu    t5, t5, v1
    b       add_widths
    addiu   t6, t6, 2
@@end:
    j       widths_added
    nop
; The third count is inside the function that adds a choice (a0 list, a2 text, a3 record with the count at 8).
.org 0x00260F0C
    move    t8, ra
    move    t9, a0
    jal     width_in_glyphs
    move    a0, a2
    sw      v0, 8(a3)
    move    a0, t9
    b       0x00260F30
    move    ra, t8

; Text tables: the loader notes each string's length (a1 = text), and the strategy RPG centers names, moves and commands with it.
.org 0x001D5640
    j       width_in_glyphs
    move    a0, a1

; Strategy RPG, battle captions: copied into a ring of three slots of 60 codes inside an object of 0x170 bytes; a longer line
; in the last slot overwrote the vtable at 0x16C, and the game crashed when the battle ended. Three slots of 128 codes
; behind the object instead.
CAPTION_SLOTS equ 0x170
.org 0x00251670
    addiu   a0, zero, CAPTION_SLOTS + 3 * 0x100
.org 0x0028C464
    sll     v0, v1, 8
    nop
    nop
    addu    v0, a0, v0
    addiu   a2, v0, CAPTION_SLOTS
.org 0x0028C4A4
    sll     v0, v1, 8
    nop
    nop
    addu    v0, a0, v0
    jr      ra
    addiu   v0, v0, CAPTION_SLOTS

; Strategy RPG, words for what were single kanji (layout.squeezed): six emotions, 30px apart instead of 22, in the unit card ..
.org 0x001E5794
    addiu   t0, zero, 0x12
.org 0x001E57CC
    addiu   t0, t0, 30
; .. and in the emotion window (x is the window's plus this) ..
.org 0x001F2390
    addiu   v1, v1, 0x10
.org 0x001F23B4
    addiu   v1, v1, 0x10 + 30
.org 0x001F23D8
    addiu   v1, v1, 0x10 + 60
.org 0x001F23FC
    addiu   v1, v1, 0x10 + 90
.org 0x001F2420
    addiu   v1, v1, 0x10 + 120
.org 0x001F2444
    addiu   v1, v1, 0x10 + 150
; .. and the terrains of a move, 32px in front of their grades instead of 18 (Move Stats + Select Move).
.org 0x001F4EB0
    addiu   t1, zero, 394
.org 0x001F4EB8
    addiu   t0, zero, 448
.org 0x001F4EC0
    addiu   a3, zero, 502
.org 0x001F4EC8
    addiu   v1, zero, 556
.org 0x00204F40
    addiu   t1, zero, 394
.org 0x00204F48
    addiu   t0, zero, 448
.org 0x00204F50
    addiu   a3, zero, 502
.org 0x00204F58
    addiu   v1, zero, 556

; Love sim, birth date: the code draws these two kanji itself. "1 month 1 day" becomes "1／ 1".
.org 0x002BCF60
    addiu   a1, zero, 1781
.org 0x002BCF68
    move    a0, zero

; icon.sys: the memory card title is copied from save_title (the native one holds 8 characters); its second
; line starts TITLE_BREAK bytes in.
.org 0x0024AFF0
    lui     a1, hi(save_title)
.org 0x0024B018
    addiu   a1, a1, lo(save_title)
    addiu   v1, zero, TITLE_BREAK

; Memory card boot/save/ending-save/load icon.sys checks compare all 0x3C4 bytes against the template built
; at 0x0024AFD0. Start at 0x104 (skipping TITLE_BREAK at +0x06 and the 68-byte title at +0xC0..+0x103) so
; both original Japanese saves and English saves load without a false "corrupted data" prompt.
.org 0x0023F750
    addiu   a2, zero, 0x104
.org 0x0023F758
    lb      a0, 0x104(s0)
    lb      v1, 0x104(s1)
.org 0x00240EE0
    addiu   a2, zero, 0x104
.org 0x00240EE8
    lb      a0, 0x104(s0)
    lb      v1, 0x104(s1)
.org 0x00243B90
    addiu   a2, zero, 0x104
.org 0x00243B98
    lb      a0, 0x104(s0)
    lb      v1, 0x104(s1)
.org 0x002462B0
    addiu   a2, zero, 0x104
.org 0x002462B8
    lb      a0, 0x104(s0)
    lb      v1, 0x104(s1)
.org 0x00247940
    addiu   a2, zero, 0x104
.org 0x00247948
    lb      a0, 0x104(s0)
    lb      v1, 0x104(s1)

.close
