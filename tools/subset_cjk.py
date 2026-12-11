"""muse_font_cjk_16.c（Unifont・全漢字とハングル）を、日本語で使う字だけに減らす。

残す字: U+3000-30FF（記号・かな）、U+FF00-FFEF（全角）、cp932 で表せる漢字（JIS X 0208 第1・第2水準と NEC/IBM 拡張）。
落とす字: ハングル（U+1100-11FF・3130-318F・AC00-D7AF）、cp932 に無い漢字。

使い方: python -I -X utf8 subset_cjk.py <元の .c> <出力の .c>
引数が無ければ何もしない。元のファイルは書き換えない。
"""
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")


def keep_set():
    s = set(range(0x3000, 0x3100)) | set(range(0xFF00, 0xFFF0))
    for hi in range(0x81, 0xF0):
        for lo in range(0x40, 0xFD):
            try:
                ch = bytes([hi, lo]).decode("cp932")
            except UnicodeDecodeError:
                continue
            if len(ch) == 1 and 0x4E00 <= ord(ch) <= 0x9FFF:
                s.add(ord(ch))
    return s


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 0
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, encoding="utf-8").read()

    # ビットマップ: 「/* U+XXXX "x" */」の後ろの 16 進の並び
    bm_start = text.index("glyph_bitmap[] = {")
    bm_end = text.index("};", bm_start)
    bm_body = text[bm_start:bm_end]
    blocks = re.split(r"/\* U\+([0-9A-F]+) [^*]*\*/", bm_body)
    glyphs = []  # (cp, bytes)
    for i in range(1, len(blocks), 2):
        cp = int(blocks[i], 16)
        data = [int(x, 16) for x in re.findall(r"0x[0-9a-fA-F]+", blocks[i + 1])]
        glyphs.append((cp, data))

    # 字の説明: id 0 は予約、以降は上と同じ順
    dsc_start = text.index("glyph_dsc[] = {")
    dsc_end = text.index("};", dsc_start)
    dsc = re.findall(
        r"\{\.bitmap_index = (\d+), \.adv_w = (-?\d+), \.box_w = (\d+), \.box_h = (\d+), \.ofs_x = (-?\d+), \.ofs_y = (-?\d+)\}",
        text[dsc_start:dsc_end],
    )
    assert len(dsc) == len(glyphs) + 1, (len(dsc), len(glyphs))
    # 並びが bitmap_index と合っているか
    pos = 0
    for (cp, data), d in zip(glyphs, dsc[1:]):
        assert int(d[0]) == pos, (hex(cp), d[0], pos)
        pos += len(data)
    cps = [g[0] for g in glyphs]
    assert cps == sorted(cps)

    keep = keep_set()
    sel = [(g, d) for g, d in zip(glyphs, dsc[1:]) if g[0] in keep]
    missing = sorted(keep - set(cps))

    out = []
    out.append("/* muse_font_cjk_16 を日本語の字（U+3000-30FF・U+FF00-FFEF・cp932 の漢字）だけに減らしたもの。\n")
    out.append(" * 元: Unifont 16px 1bpp（lv_font_conv の出力）。作り方: subset_cjk.py */\n\n")
    out.append('#include "lvgl.h"\n\n')
    out.append("static LV_ATTRIBUTE_LARGE_CONST const uint8_t glyph_bitmap[] = {\n")
    idx = 0
    new_dsc = []
    for (cp, data), d in sel:
        out.append("    /* U+%04X */ " % cp + ", ".join("0x%x" % b for b in data) + ",\n")
        new_dsc.append((idx,) + tuple(d[1:]))
        idx += len(data)
    out.append("};\n\n")
    out.append("static const lv_font_fmt_txt_glyph_dsc_t glyph_dsc[] = {\n")
    out.append("    {.bitmap_index = 0, .adv_w = 0, .box_w = 0, .box_h = 0, .ofs_x = 0, .ofs_y = 0},\n")
    for d in new_dsc:
        out.append("    {.bitmap_index = %d, .adv_w = %s, .box_w = %s, .box_h = %s, .ofs_x = %s, .ofs_y = %s},\n" % d)
    out.append("};\n\n")
    first = sel[0][0][0]
    last = sel[-1][0][0]
    assert last - first < 0x10000
    out.append("static const uint16_t unicode_list[] = {\n")
    ofs = [g[0] - first for g, _ in sel]
    for i in range(0, len(ofs), 12):
        out.append("    " + ", ".join("0x%x" % o for o in ofs[i:i + 12]) + ",\n")
    out.append("};\n\n")
    out.append("static const lv_font_fmt_txt_cmap_t cmaps[] = {\n")
    out.append("    {.range_start = %d, .range_length = %d, .glyph_id_start = 1,\n" % (first, last - first + 1))
    out.append("     .unicode_list = unicode_list, .glyph_id_ofs_list = NULL, .list_length = %d,\n" % len(sel))
    out.append("     .type = LV_FONT_FMT_TXT_CMAP_SPARSE_TINY}\n};\n\n")
    out.append("static const lv_font_fmt_txt_dsc_t font_dsc = {\n")
    out.append("    .glyph_bitmap = glyph_bitmap, .glyph_dsc = glyph_dsc, .cmaps = cmaps,\n")
    out.append("    .kern_dsc = NULL, .kern_scale = 0, .cmap_num = 1, .bpp = 1, .kern_classes = 0, .bitmap_format = 0,\n};\n\n")

    # 公開の lv_font_t は元の書き方をそのまま使う（line_height などを変えない）
    lh = re.search(r"\.line_height = (\d+)", text).group(1)
    bl = re.search(r"\.base_line = (-?\d+)", text).group(1)
    out.append("const lv_font_t muse_font_cjk_16 = {\n")
    out.append("    .get_glyph_dsc = lv_font_get_glyph_dsc_fmt_txt,\n")
    out.append("    .get_glyph_bitmap = lv_font_get_bitmap_fmt_txt,\n")
    out.append("    .line_height = %s,\n    .base_line = %s,\n" % (lh, bl))
    out.append("    .subpx = LV_FONT_SUBPX_NONE,\n    .underline_position = 0,\n    .underline_thickness = 0,\n")
    out.append("    .dsc = &font_dsc,\n    .fallback = NULL,\n    .user_data = NULL,\n};\n")
    open(dst, "w", encoding="utf-8", newline="\n").write("".join(out))

    bm_old = sum(len(g[1]) for g in glyphs)
    print("元: 字 %d・ビットマップ %d バイト" % (len(glyphs), bm_old))
    print("後: 字 %d・ビットマップ %d バイト・unicode_list %d 件" % (len(sel), idx, len(sel)))
    print("見込みの減り: ビットマップ %d + 説明 %d - 表 %d = 約 %d バイト" % (
        bm_old - idx, (len(glyphs) - len(sel)) * 8, len(sel) * 2,
        bm_old - idx + (len(glyphs) - len(sel)) * 8 - len(sel) * 2))
    print("cp932 にあって Unifont に無い字: %d 件 %s" % (len(missing), " ".join(chr(c) for c in missing[:20])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
