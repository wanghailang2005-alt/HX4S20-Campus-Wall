"""Regenerate the bilingual caption tables in osd_overlay.v from captions.json."""
import json
import re
from pathlib import Path

from PIL import ImageFont

from generate_post_rom import glyph_rows

ROOT = Path(__file__).parent
RTL = ROOT / "src/user_source/hdl_source/OSD/osd_overlay.v"
START = "    // ==== 以下由 "
END = "    // ==== 生成区结束 ===="


def table(name, width, index_width, values, default=0):
    return [
        f"    function [{width - 1}:0] {name};",
        f"        input [{index_width - 1}:0] idx;",
        "        begin",
        "            case (idx)",
        *(f"                {index_width}'d{i}: {name} = {width}'d{v};" for i, v in enumerate(values)),
        f"                default: {name} = {width}'d{default};",
        "            endcase",
        "        end",
        "    endfunction",
        "",
    ]


def main():
    captions = json.loads((ROOT / "captions.json").read_text(encoding="utf-8"))
    chinese, english = zip(*captions)
    text_zh, text_en = "".join(chinese), "".join(english)
    chars = list(dict.fromkeys(text_zh))
    # These limits follow the fixed address widths in osd_overlay.v.
    assert len(captions) == 6
    assert len(text_zh) <= 512 and len(chars) <= 256 and max(map(len, chinese)) * 16 + 600 < 2048
    assert len(text_en) <= 1024 and max(map(len, english)) < 256

    font = ImageFont.truetype(r"C:\Windows\Fonts\simsun.ttc", 16)
    lines = [
        START + "generate_captions.py 自动生成，请勿手工修改 ====",
        "    // Order: lost and found, campus news, anti-scam, honors, campus map, emergency.",
        f"    localparam integer ZH_TOTAL = {len(text_zh)};",
        f"    localparam integer ZH_GLYPHS = {len(chars)};",
    ]
    for prefix, strings, width in (("cap", chinese, 9), ("en", english, 10)):
        lengths = list(map(len, strings))
        lines += table(prefix + "_start", width, 3, [sum(lengths[:i]) for i in range(6)])
        lines += table(prefix + "_len", 8, 3, lengths)
    lines += table("cap_char", 8, 9, map(chars.index, text_zh))
    lines += [
        "    function [15:0] zh_glyph_row;",
        "        input [7:0] g;",
        "        input [3:0] row;",
        "        reg [255:0] bmp;",
        "        begin",
        "            case (g)",
    ]
    for index, char in enumerate(chars):
        bitmap = "".join(f"{row:04x}" for row in glyph_rows(font, char))
        assert int(bitmap, 16), f"Blank glyph: {char}"
        lines.append(f"                8'd{index}: bmp = 256'h{bitmap}; // {char}")
    lines += [
        "                default: bmp = 256'h0;",
        "            endcase",
        "            zh_glyph_row = bmp[255 - {row, 4'b0000} -: 16];",
        "        end",
        "    endfunction",
        "",
    ]
    lines += table("en_char", 8, 10, map(ord, text_en), 32)
    lines.append(END)

    rtl = RTL.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in rtl else "\n"
    pattern = re.escape(START) + ".*?" + re.escape(END)
    rtl, count = re.subn(pattern, lambda _: newline.join(lines), rtl, flags=re.DOTALL)
    assert count == 1
    RTL.write_bytes(rtl.encode("utf-8"))


if __name__ == "__main__":
    main()
