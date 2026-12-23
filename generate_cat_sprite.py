"""Generate the 48x48 16-color Campus Cat ('银杏警长' Ginkgo Sheriff) hardware Sprite Engine RTL and sprite sheet PNG."""
from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# 4-bit (16-entry) Curated Ginkgo Sheriff Palette:
#  0: Transparent
#  1: #16141E - Jet black outline & pupils
#  2: #282534 - Deep charcoal fur shadow
#  3: #383446 - Main charcoal tuxedo fur
#  4: #524C64 - Mid charcoal fur highlight
#  5: #746E86 - Soft grey fur rim
#  6: #FFFBF2 - Pure warm white muzzle/paws/belly/catchlight
#  7: #EDE3D0 - Cream white shading
#  8: #C8B9A6 - Soft warm shadow
#  9: #F7B4B4 - Soft pink inner ear
# 10: #E87A82 - Rosy pink mouth / ear shade
# 11: #3868F0 - Bright blue collar highlight
# 12: #2248C8 - Royal blue collar
# 13: #162E88 - Deep navy collar shadow
# 14: #FCD848 - Bright golden ginkgo & eye highlight
# 15: #E8A820 - Warm amber gold iris & ginkgo shade

PALETTE = [
    None,                    # 0: transparent
    (0x16, 0x14, 0x1E),      # 1
    (0x28, 0x25, 0x34),      # 2
    (0x38, 0x34, 0x46),      # 3
    (0x52, 0x4C, 0x64),      # 4
    (0x74, 0x6E, 0x86),      # 5
    (0xFF, 0xFB, 0xF2),      # 6
    (0xED, 0xE3, 0xD0),      # 7
    (0xC8, 0xB9, 0xA6),      # 8
    (0xF7, 0xB4, 0xB4),      # 9
    (0xE8, 0x7A, 0x82),      # 10
    (0x38, 0x68, 0xF0),      # 11
    (0x22, 0x48, 0xC8),      # 12
    (0x16, 0x2E, 0x88),      # 13
    (0xFC, 0xD8, 0x48),      # 14
    (0xE8, 0xA8, 0x20),      # 15
]

FRAME_CROPS = [
    ("WALK_A",        (26,  492, 178, 614), True),
    ("WALK_B",        (202, 492, 348, 614), True),
    ("IDLE_SIT",      (376, 492, 494, 614), True),
    ("SLEEP_CURL",    (518, 492, 644, 614), True),
    ("HAPPY_JUMP",    (679, 492, 815, 614), False),
    ("ALERT_BRISTLE", (844, 492, 989, 614), True),
]

HEART_8X8 = [
    ".##..##.",
    "#PP##PP#",
    "#PPPPPP#",
    "#PPPPPP#",
    ".#PPPP#.",
    "..#PP#..",
    "...##...",
    "........",
]

SLEEP_Z_8X8 = [
    ".######.",
    ".....#..",
    "....#...",
    "...#....",
    "..#.....",
    ".#......",
    ".######.",
    "........",
]

ALERT_8X8 = [
    "G..G...G",
    "G..G..G.",
    ".G.G..G.",
    ".G.G.G..",
    "........",
    ".G.G.G..",
    "........",
    "........",
]


def is_bg_or_shadow(r: int, g: int, b: int) -> bool:
    """Detect cream backdrop (254,243,225) and warm beige/grey ground drop-shadow outside the outline."""
    if abs(r - 254) + abs(g - 243) + abs(b - 225) < 75:
        return True
    # Light warm beige/grey ground shadow underneath paws (around RGB 153..175, 138..158, 135..158)
    if r > 140 and g > 126 and b > 124 and (max(r, g, b) - min(r, g, b) < 35):
        return True
    return False


def nearest_palette_index(r: int, g: int, b: int) -> int:
    best_idx = 1
    best_dist = 10**12
    for idx in range(1, 16):
        pr, pg, pb = PALETTE[idx]
        # Perceptually weighted squared RGB distance
        dr = r - pr
        dg = g - pg
        db = b - pb
        dist = 3 * dr * dr + 4 * dg * dg + 2 * db * db
        if dist < best_dist:
            best_dist = dist
            best_idx = idx
    return best_idx


def extract_clean_foreground(crop_img: Image.Image) -> Image.Image:
    """Outside-in BFS removes backdrop/shadow; largest component removes stray particles."""
    cw, ch = crop_img.size
    pw, ph = cw + 4, ch + 4
    padded = Image.new("RGB", (pw, ph), (254, 243, 225))
    padded.paste(crop_img, (2, 2))
    px = padded.load()

    visited_bg = [[False] * pw for _ in range(ph)]
    q = deque()
    for xx in range(pw):
        q.append((xx, 0))
        q.append((xx, ph - 1))
        visited_bg[0][xx] = True
        visited_bg[ph - 1][xx] = True
    for yy in range(ph):
        q.append((0, yy))
        q.append((pw - 1, yy))
        visited_bg[yy][0] = True
        visited_bg[yy][pw - 1] = True

    while q:
        cx, cy = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < pw and 0 <= ny < ph and not visited_bg[ny][nx]:
                if is_bg_or_shadow(*px[nx, ny]):
                    visited_bg[ny][nx] = True
                    q.append((nx, ny))

    # Connected components of foreground pixels (8-connected)
    comp_id = [[-1] * pw for _ in range(ph)]
    best_comp = -1
    best_count = 0
    cid = 0
    for yy in range(ph):
        for xx in range(pw):
            if not visited_bg[yy][xx] and comp_id[yy][xx] == -1:
                pts = []
                cq = deque([(xx, yy)])
                comp_id[yy][xx] = cid
                while cq:
                    qx, qy = cq.popleft()
                    pts.append((qx, qy))
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            if dx == 0 and dy == 0:
                                continue
                            nx, ny = qx + dx, qy + dy
                            if 0 <= nx < pw and 0 <= ny < ph and not visited_bg[ny][nx] and comp_id[ny][nx] == -1:
                                comp_id[ny][nx] = cid
                                cq.append((nx, ny))
                if len(pts) > best_count:
                    best_count = len(pts)
                    best_comp = cid
                cid += 1

    rgba = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    rpx = rgba.load()
    xs, ys = [], []
    for yy in range(ph):
        for xx in range(pw):
            if comp_id[yy][xx] == best_comp:
                r, g, b = px[xx, yy]
                rpx[xx, yy] = (r, g, b, 255)
                xs.append(xx)
                ys.append(yy)

    return rgba.crop((min(xs), min(ys), max(xs) + 1, max(ys) + 1))


def color_bleed_rgb(rgba_img: Image.Image) -> Image.Image:
    """Extrude foreground RGB into transparent pixels so LANCZOS never samples black/cream halos."""
    w, h = rgba_img.size
    src = rgba_img.load()
    rgb_grid = [[None] * w for _ in range(h)]
    q = deque()
    for y in range(h):
        for x in range(w):
            r, g, b, a = src[x, y]
            if a > 128:
                rgb_grid[y][x] = (r, g, b)
                q.append((x, y))
    while q:
        x, y = q.popleft()
        col = rgb_grid[y][x]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and rgb_grid[ny][nx] is None:
                rgb_grid[ny][nx] = col
                q.append((nx, ny))
    out = Image.new("RGB", (w, h))
    opx = out.load()
    for y in range(h):
        for x in range(w):
            opx[x, y] = rgb_grid[y][x] or (0x16, 0x14, 0x1E)
    return out


def extract_all_frames(ref_path: Path):
    ref_img = Image.open(ref_path).convert("RGB")
    cleaned = []
    for name, box, align_bottom in FRAME_CROPS:
        crop = ref_img.crop(box)
        fg = extract_clean_foreground(crop)
        cleaned.append((name, fg, align_bottom))

    # Uniform scale across all 6 frames so largest dimension fits in 46x46 of 48x48 canvas
    max_dim = max(max(fg.size[0], fg.size[1]) for _, fg, _ in cleaned)
    scale = 46.0 / float(max_dim)

    frames_pal = []
    for name, fg, align_bottom in cleaned:
        nw = max(1, int(round(fg.size[0] * scale)))
        nh = max(1, int(round(fg.size[1] * scale)))

        bleed_rgb = color_bleed_rgb(fg).resize((nw, nh), Image.Resampling.LANCZOS)
        alpha_rs = fg.getchannel("A").resize((nw, nh), Image.Resampling.LANCZOS)

        ox = (48 - nw) // 2
        oy = (47 - nh) if align_bottom else (48 - nh) // 2
        oy = max(0, min(48 - nh, oy))

        grid = [[0] * 48 for _ in range(48)]
        bpx = bleed_rgb.load()
        apx = alpha_rs.load()
        for yy in range(nh):
            for xx in range(nw):
                if apx[xx, yy] >= 152:
                    grid[oy + yy][ox + xx] = nearest_palette_index(*bpx[xx, yy])

        # Anti-halo cleanup: outer silhouette pixels quantized to light grey/cream (4,5,7,8) bordering dark outline (1,2) without white (6) -> snap to outline (1)
        cleaned_grid = [row[:] for row in grid]
        for yy in range(48):
            for xx in range(48):
                idx = grid[yy][xx]
                if idx in (4, 5, 7, 8):
                    touches_bg = False
                    touches_dark = False
                    touches_white = False
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = xx + dx, yy + dy
                        if nx < 0 or nx >= 48 or ny < 0 or ny >= 48 or grid[ny][nx] == 0:
                            touches_bg = True
                        elif grid[ny][nx] in (1, 2):
                            touches_dark = True
                        elif grid[ny][nx] == 6:
                            touches_white = True
                    if touches_bg and touches_dark and not touches_white:
                        cleaned_grid[yy][xx] = 1

        frames_pal.append((name, cleaned_grid))
    return frames_pal


def encode_8pix_word32(grid_row, word_idx: int) -> int:
    val = 0
    base = word_idx * 8
    for i in range(8):
        val = (val << 4) | (grid_row[base + i] & 0xF)
    return val


def render_preview(frames_pal, out_path: Path):
    scale = 4
    pad = 12
    tile = 48 * scale
    cols = 3
    rows_cnt = 2
    cell_w = tile * 2 + pad * 3
    cell_h = tile + 48
    sheet_w = cols * cell_w + 220
    sheet_h = rows_cnt * cell_h + 52

    img = Image.new("RGB", (sheet_w, sheet_h), (0xFA, 0xF3, 0xE0))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 14)
    except OSError:
        font = ImageFont.load_default()

    draw.text((16, 12), "GINKGO SHERIFF - 48x48 16-COLOR SPRITE SHEET (LIGHT + DARK BG CHECK)", fill=(0x1C, 0x35, 0x62), font=font)

    for idx, (name, grid) in enumerate(frames_pal):
        r = idx // cols
        c = idx % cols
        ox_l = c * cell_w + pad
        ox_d = ox_l + tile + pad
        oy = r * cell_h + 46

        draw.rectangle([ox_l - 2, oy - 2, ox_l + tile + 2, oy + tile + 2], fill=(0xEE, 0xE5, 0xCF), outline=(0x28, 0x56, 0xE0), width=2)
        draw.rectangle([ox_d - 2, oy - 2, ox_d + tile + 2, oy + tile + 2], fill=(0x12, 0x22, 0x3A), outline=(0x28, 0x56, 0xE0), width=2)

        for yy in range(48):
            for xx in range(48):
                pidx = grid[yy][xx]
                if pidx == 0:
                    continue
                rgb = PALETTE[pidx]
                draw.rectangle([ox_l + xx * scale, oy + yy * scale, ox_l + (xx + 1) * scale - 1, oy + (yy + 1) * scale - 1], fill=rgb)
                draw.rectangle([ox_d + xx * scale, oy + yy * scale, ox_d + (xx + 1) * scale - 1, oy + (yy + 1) * scale - 1], fill=rgb)
        draw.text((ox_l, oy + tile + 8), f"{idx}: {name} (48x48)", fill=(0x1C, 0x35, 0x62), font=font)

    # Render 8x8 particles at 2x (=16x16 in game) on the right
    px = cols * cell_w + 20
    draw.text((px, 46), "2x PARTICLES (16x16)", fill=(0x1C, 0x35, 0x62), font=font)
    for title, icon, iy, col_map in (
        ("HEART (Pet K3)", HEART_8X8, 76, {"#": (0x16, 0x14, 0x1E), "P": (0xFF, 0x5C, 0x8A)}),
        ("SLEEP Z (Idle)", SLEEP_Z_8X8, 206, {"#": (0x9B, 0xB6, 0xD5)}),
        ("ALERT !!! (Emerg)", ALERT_8X8, 336, {"G": (0xFC, 0xD8, 0x48)}),
    ):
        draw.rectangle([px - 4, iy - 4, px + 8 * 10 + 4, iy + 8 * 10 + 4], fill=(0x12, 0x22, 0x3A), outline=(0x28, 0x56, 0xE0))
        for yy in range(8):
            for xx in range(8):
                ch = icon[yy][xx]
                if ch in col_map:
                    draw.rectangle([px + xx * 10, iy + yy * 10, px + (xx + 1) * 10 - 1, iy + (yy + 1) * 10 - 1], fill=col_map[ch])
        draw.text((px, iy + 88), title, fill=(0x1C, 0x35, 0x62), font=font)

    img.save(out_path)


def generate_verilog(frames_pal, out_path: Path):
    lines = [
        "`timescale 1ns/1ps",
        "// Generated by generate_cat_sprite.py from cat_reference.jpg.",
        "// Campus Cat ('Ginkgo Sheriff') 48x48 16-Color Hardware Sprite Engine (T0->T1->T2).",
        "module campus_cat_sprite (",
        "    input  wire        clk,",
        "    input  wire        rst,",
        "    input  wire        in_de,",
        "    input  wire        in_vs,",
        "    input  wire [9:0]  x,",
        "    input  wire [8:0]  y,",
        "    input  wire        image_valid,",
        "    input  wire [2:0]  image_index,",
        "    input  wire        emergency_mode,",
        "    input  wire        settings_visible,",
        "    input  wire        pet_trigger_toggle,",
        "    input  wire        cat_enable,",
        "    input  wire [23:0] accent_color,",
        "    output wire        bubble_text_req,",
        "    output wire [2:0]  bubble_page,",
        "    output wire [5:0]  bubble_cell,",
        "    output wire [3:0]  bubble_glyph_y,",
        "    output reg         cat_pix_valid_d2,",
        "    output reg  [23:0] cat_pix_rgb_d2,",
        "    output reg         bubble_bg_valid_d2,",
        "    output reg  [23:0] bubble_bg_rgb_d2",
        ");",
        "    localparam [2:0] ST_WALK  = 3'd0,",
        "                     ST_SIT   = 3'd1,",
        "                     ST_SLEEP = 3'd2,",
        "                     ST_JUMP  = 3'd3,",
        "                     ST_ALERT = 3'd4;",
        "",
        "    // 48x48 sprite standing on y=345 (just above Alpha glass strip at y=346..374)",
        "    localparam [9:0] CAT_MIN_X = 10'd160;",
        "    localparam [9:0] CAT_MAX_X = 10'd400;",
        "    localparam [8:0] GROUND_Y  = 9'd298;",
        "",
        "    // Frame-blanking FSM & LFSR",
        "    reg        prev_vs;",
        "    reg [2:0]  prev_page;",
        "    reg        prev_pet_toggle;",
        "    reg        prev_emergency;",
        "    reg [2:0]  cat_state;",
        "    reg [9:0]  cat_x;",
        "    reg        cat_dir;          // 1 = right, 0 = left",
        "    reg [8:0]  state_timer;",
        "    reg [8:0]  bubble_timer;",
        "    reg [4:0]  jump_step;",
        "    reg [5:0]  heart_timer;",
        "    reg [4:0]  anim_tick;",
        "    reg        walk_phase;",
        "    reg [7:0]  lfsr;",
        "",
        "    wire frame_tick = prev_vs && !in_vs && !in_de;",
        "    wire [7:0] lfsr_next = {lfsr[6:0], lfsr[7] ^ lfsr[5] ^ lfsr[4] ^ lfsr[3]};",
        "",
        "    // Parabolic jump arc LUT (0..14 px lift over 24 frames, multiplier-free)",
        "    reg [3:0] jump_dy;",
        "    always @* begin",
        "        case (jump_step)",
        "            5'd0:  jump_dy = 4'd2;",
        "            5'd1:  jump_dy = 4'd4;",
        "            5'd2:  jump_dy = 4'd6;",
        "            5'd3:  jump_dy = 4'd8;",
        "            5'd4:  jump_dy = 4'd10;",
        "            5'd5:  jump_dy = 4'd11;",
        "            5'd6:  jump_dy = 4'd12;",
        "            5'd7:  jump_dy = 4'd13;",
        "            5'd8:  jump_dy = 4'd14;",
        "            5'd9:  jump_dy = 4'd14;",
        "            5'd10: jump_dy = 4'd14;",
        "            5'd11: jump_dy = 4'd14;",
        "            5'd12: jump_dy = 4'd14;",
        "            5'd13: jump_dy = 4'd13;",
        "            5'd14: jump_dy = 4'd12;",
        "            5'd15: jump_dy = 4'd11;",
        "            5'd16: jump_dy = 4'd10;",
        "            5'd17: jump_dy = 4'd8;",
        "            5'd18: jump_dy = 4'd6;",
        "            5'd19: jump_dy = 4'd4;",
        "            5'd20: jump_dy = 4'd2;",
        "            default: jump_dy = 4'd0;",
        "        endcase",
        "    end",
        "",
        "    always @(posedge clk or posedge rst) begin",
        "        if (rst) begin",
        "            prev_vs         <= 1'b0;",
        "            prev_page       <= 3'd0;",
        "            prev_pet_toggle <= 1'b0;",
        "            prev_emergency  <= 1'b0;",
        "            cat_state       <= ST_WALK;",
        "            cat_x           <= 10'd260;",
        "            cat_dir         <= 1'b1;",
        "            state_timer     <= 9'd180;",
        "            bubble_timer    <= 9'd180;",
        "            jump_step       <= 5'd0;",
        "            heart_timer     <= 6'd0;",
        "            anim_tick       <= 5'd0;",
        "            walk_phase      <= 1'b0;",
        "            lfsr            <= 8'hA5;",
        "        end else begin",
        "            prev_vs <= in_vs;",
        "            if (frame_tick) begin",
        "                lfsr           <= (lfsr_next == 8'd0) ? 8'hA5 : lfsr_next;",
        "                prev_emergency <= emergency_mode;",
        "                anim_tick      <= anim_tick + 5'd1;",
        "                if (anim_tick[2:0] == 3'd7)",
        "                    walk_phase <= ~walk_phase;",
        "                if (heart_timer != 6'd0)",
        "                    heart_timer <= heart_timer - 6'd1;",
        "",
        "                if (emergency_mode) begin",
        "                    cat_state    <= ST_ALERT;",
        "                    bubble_timer <= 9'd60;",
        "                    if (!prev_emergency)",
        "                        jump_step <= 5'd0;",
        "                    else if (jump_step < 5'd21)",
        "                        jump_step <= jump_step + 5'd1;",
        "                end else if (prev_emergency) begin",
        "                    cat_state    <= ST_SIT;",
        "                    state_timer  <= 9'd120;",
        "                    bubble_timer <= 9'd120;",
        "                    jump_step    <= 5'd0;",
        "                end else if ((pet_trigger_toggle != prev_pet_toggle) || (image_valid && (image_index != prev_page))) begin",
        "                    if (pet_trigger_toggle != prev_pet_toggle) begin",
        "                        prev_pet_toggle <= pet_trigger_toggle;",
        "                        heart_timer     <= 6'd48;",
        "                    end",
        "                    if (image_valid && (image_index != prev_page))",
        "                        prev_page <= image_index;",
        "                    cat_state    <= ST_JUMP;",
        "                    jump_step    <= 5'd0;",
        "                    bubble_timer <= 9'd240;",
        "                end else begin",
        "                    if (bubble_timer != 9'd0)",
        "                        bubble_timer <= bubble_timer - 9'd1;",
        "                    case (cat_state)",
        "                        ST_JUMP: begin",
        "                            if (jump_step >= 5'd21) begin",
        "                                cat_state   <= ST_SIT;",
        "                                state_timer <= 9'd120;",
        "                                jump_step   <= 5'd0;",
        "                            end else begin",
        "                                jump_step <= jump_step + 5'd1;",
        "                            end",
        "                        end",
        "                        ST_WALK: begin",
        "                            if (anim_tick[0]) begin",
        "                                if (cat_dir) begin",
        "                                    if (cat_x >= CAT_MAX_X) cat_dir <= 1'b0;",
        "                                    else cat_x <= cat_x + 10'd1;",
        "                                end else begin",
        "                                    if (cat_x <= CAT_MIN_X) cat_dir <= 1'b1;",
        "                                    else cat_x <= cat_x - 10'd1;",
        "                                end",
        "                            end",
        "                            if (state_timer == 9'd0) begin",
        "                                cat_state   <= ST_SIT;",
        "                                state_timer <= 9'd120 + {3'd0, lfsr[5:0]};",
        "                                if (lfsr[6]) bubble_timer <= 9'd120;",
        "                            end else begin",
        "                                state_timer <= state_timer - 9'd1;",
        "                            end",
        "                        end",
        "                        ST_SIT: begin",
        "                            if (state_timer == 9'd0) begin",
        "                                if (lfsr[0]) begin",
        "                                    cat_state   <= ST_SLEEP;",
        "                                    state_timer <= 9'd200 + {3'd0, lfsr[5:0]};",
        "                                end else begin",
        "                                    cat_state   <= ST_WALK;",
        "                                    state_timer <= 9'd160 + {2'd0, lfsr[6:0]};",
        "                                end",
        "                            end else begin",
        "                                state_timer <= state_timer - 9'd1;",
        "                            end",
        "                        end",
        "                        ST_SLEEP: begin",
        "                            if (state_timer == 9'd0) begin",
        "                                cat_state   <= ST_WALK;",
        "                                state_timer <= 9'd180 + {2'd0, lfsr[6:0]};",
        "                            end else begin",
        "                                state_timer <= state_timer - 9'd1;",
        "                            end",
        "                        end",
        "                        default: begin",
        "                            cat_state   <= ST_WALK;",
        "                            state_timer <= 9'd180;",
        "                        end",
        "                    endcase",
        "                end",
        "            end",
        "        end",
        "    end",
        "",
        "    // Frame animation selector",
        "    reg [2:0] anim_frame;",
        "    always @* begin",
        "        case (cat_state)",
        "            ST_WALK:  anim_frame = walk_phase ? 3'd1 : 3'd0;",
        "            ST_SIT:   anim_frame = 3'd2;",
        "            ST_SLEEP: anim_frame = 3'd3;",
        "            ST_JUMP:  anim_frame = 3'd4;",
        "            default:  anim_frame = 3'd5;",
        "        endcase",
        "    end",
        "",
        "    wire [8:0] active_jump = (cat_state == ST_JUMP || (cat_state == ST_ALERT && jump_step < 5'd12)) ? {5'd0, jump_dy} : 9'd0;",
        "    wire [8:0] cat_y_draw  = GROUND_Y - active_jump;",
        "",
        "    // T0 Combinational Geometry (48x48 sprite box)",
        "    wire active_layer = cat_enable && in_de && (image_valid || emergency_mode) && (x < 10'd479) && (y >= 9'd48) && (y < 9'd375);",
        "    wire cat_hit      = active_layer && (x >= cat_x) && (x < cat_x + 10'd48) && (y >= cat_y_draw) && (y < cat_y_draw + 9'd48);",
        "    wire [5:0] rel_x  = x - cat_x;",
        "    wire [5:0] rel_y  = y - cat_y_draw;",
        "    // Walking frames (0..1) mirror based on cat_dir; front/expressive poses preserve left-upright / right-floppy ear",
        "    wire flip_x       = (cat_state == ST_WALK) && !cat_dir;",
        "    wire [5:0] sp_col = flip_x ? (6'd47 - rel_x) : rel_x;",
        "    wire [5:0] sp_row = rel_y;",
        "",
        "    // Multiplier-free ROM address: (anim_frame * 48 + sp_row) * 6 + sp_col[5:3]",
        "    wire [8:0] frame_row = {1'b0, anim_frame, 5'd0} + {2'b0, anim_frame, 4'd0} + {3'd0, sp_row};",
        "    wire [10:0] rom_addr = {frame_row, 2'd0} + {1'b0, frame_row, 1'd0} + {8'd0, sp_col[5:3]};",
        "",
        "    // 16x16 Floating Particles (8x8 at 2x): Pink Heart on pet trigger, Golden '!!!' on emergency, Sleep Zzz on ST_SLEEP",
        "    wire show_heart = (heart_timer != 6'd0);",
        "    wire show_alert = !show_heart && (cat_state == ST_ALERT);",
        "    wire show_sleep = !show_heart && !show_alert && (cat_state == ST_SLEEP);",
        "    wire [5:0] part_lift = show_heart ? ((6'd48 - heart_timer) >> 1) : (show_alert ? {5'd0, anim_tick[3]} : {2'd0, anim_tick[4:1]});",
        "    wire [9:0] part_x0 = (cat_x + 10'd38 < 10'd460) ? (cat_x + 10'd38) : 10'd460;",
        "    wire [8:0] part_y0 = cat_y_draw - 9'd12 - {3'd0, part_lift};",
        "    wire part_box = active_layer && (show_heart || show_alert || show_sleep) &&",
        "                    (x >= part_x0) && (x < part_x0 + 10'd16) && (y >= part_y0) && (y < part_y0 + 9'd16);",
        "    wire [3:0] px_x_raw = x - part_x0;",
        "    wire [3:0] px_y_raw = y - part_y0;",
        "    wire [2:0] px_x     = px_x_raw[3:1];",
        "    wire [2:0] px_y     = px_y_raw[3:1];",
        "",
        "    reg [7:0] heart_bits, sleep_bits, alert_bits;",
        "    always @* begin",
        "        case (px_y)",
    ]
    for yy, row in enumerate(HEART_8X8):
        bits = "".join("1" if ch != "." else "0" for ch in row)
        lines.append(f"            3'd{yy}: heart_bits = 8'b{bits};")
    lines += [
        "            default: heart_bits = 8'd0;",
        "        endcase",
        "        case (px_y)",
    ]
    for yy, row in enumerate(SLEEP_Z_8X8):
        bits = "".join("1" if ch != "." else "0" for ch in row)
        lines.append(f"            3'd{yy}: sleep_bits = 8'b{bits};")
    lines += [
        "            default: sleep_bits = 8'd0;",
        "        endcase",
        "        case (px_y)",
    ]
    for yy, row in enumerate(ALERT_8X8):
        bits = "".join("1" if ch != "." else "0" for ch in row)
        lines.append(f"            3'd{yy}: alert_bits = 8'b{bits};")
    lines += [
        "            default: alert_bits = 8'd0;",
        "        endcase",
        "    end",
        "",
        "    reg [7:0] heart_fill, alert_fill;",
        "    always @* begin",
        "        case (px_y)",
    ]
    for yy, row in enumerate(HEART_8X8):
        bits = "".join("1" if ch == "P" else "0" for ch in row)
        lines.append(f"            3'd{yy}: heart_fill = 8'b{bits};")
    lines += [
        "            default: heart_fill = 8'd0;",
        "        endcase",
        "        case (px_y)",
    ]
    for yy, row in enumerate(ALERT_8X8):
        bits = "".join("1" if ch == "G" else "0" for ch in row)
        lines.append(f"            3'd{yy}: alert_fill = 8'b{bits};")
    lines += [
        "            default: alert_fill = 8'd0;",
        "        endcase",
        "    end",
        "",
        "    wire part_hit = part_box && (show_heart ? heart_bits[3'd7 - px_x] : (show_alert ? alert_bits[3'd7 - px_x] : sleep_bits[3'd7 - px_x]));",
        "    wire [23:0] part_rgb = show_heart ? (heart_fill[3'd7 - px_x] ? 24'hff5c8a : 24'h16141e) :",
        "                           (show_alert ? (alert_fill[3'd7 - px_x] ? 24'hfcd848 : 24'h16141e) : 24'h9bb6d5);",
        "",
        "    // Speech Bubble (16px X-cell aligned, 6 chars = 96px wide, centered near cat_x + 24)",
        "    wire bubble_on = active_layer && !settings_visible && ((bubble_timer != 9'd0) || emergency_mode);",
        "    wire [5:0] raw_cell = cat_x[9:4];",
        "    wire [5:0] bub_cell_start = (raw_cell <= 6'd3) ? 6'd2 : (raw_cell >= 6'd23 ? 6'd22 : (raw_cell - 6'd1));",
        "    wire [9:0] text_x0 = {bub_cell_start, 4'b0000};",
        "    wire [8:0] text_y0 = cat_y_draw - 9'd28;",
        "    wire [9:0] bx0 = text_x0 - 10'd6;",
        "    wire [9:0] bx1 = text_x0 + 10'd102;",
        "    wire [8:0] by0 = text_y0 - 9'd4;",
        "    wire [8:0] by1 = text_y0 + 9'd20;",
        "",
        "    wire in_bub_rect = bubble_on && (x >= bx0) && (x < bx1) && (y >= by0) && (y < by1);",
        "    wire is_corner = ((x == bx0 || x == (bx1 - 10'd1)) && (y == by0 || y == (by1 - 9'd1)));",
        "    wire is_border = (x == bx0 || x == (bx1 - 10'd1) || y == by0 || y == (by1 - 9'd1));",
        "",
        "    // Pointer tail below bubble aimed at cat_x + 24",
        "    wire [9:0] tail_cx = cat_x + 10'd24;",
        "    wire [9:0] tail_dx = (x >= tail_cx) ? (x - tail_cx) : (tail_cx - x);",
        "    wire [8:0] tail_dy = y - by1;",
        "    wire in_tail = bubble_on && (y >= by1) && (y < by1 + 9'd5) && (tail_dx <= (10'd4 - {1'b0, tail_dy}));",
        "    wire tail_border = in_tail && (tail_dx == (10'd4 - {1'b0, tail_dy}));",
        "",
        "    wire bub_hit = (in_bub_rect && !is_corner) || in_tail;",
        "    wire [23:0] bub_fill = emergency_mode ? 24'h2a0d16 : 24'h102038;",
        "    wire [23:0] bub_rgb  = (is_border || tail_border) ? accent_color : bub_fill;",
        "",
        "    // T0 Combinational Text Request to campus_post_rom (row 4'd7 / 4'd11)",
        "    assign bubble_text_req = bubble_on && (x >= text_x0) && (x < text_x0 + 10'd96) && (y >= text_y0) && (y < text_y0 + 9'd16);",
        "    assign bubble_page     = emergency_mode ? 3'd5 : image_index;",
        "    assign bubble_cell     = x[9:4] - bub_cell_start;",
        "    assign bubble_glyph_y  = y[3:0] - text_y0[3:0];",
        "",
        "    // Sprite BRAM ROM: 2048 x 32 bits (6 frames x 48 rows x 6 words/row = 1728 words = 2x BRAM32K, 0x BRAM9K)",
        '    (* rom_style="bram", ram_style="bram" *) reg [31:0] sprite_rom [0:2047];',
        "    integer ri;",
        "    initial begin",
        "        for (ri = 0; ri < 2048; ri = ri + 1) sprite_rom[ri] = 32'd0;",
    ]
    for f_idx, (f_name, grid) in enumerate(frames_pal):
        lines.append(f"        // Frame {f_idx}: {f_name}")
        for r_idx in range(48):
            row_base = (f_idx * 48 + r_idx) * 6
            words = [encode_8pix_word32(grid[r_idx], w_idx) for w_idx in range(6)]
            lines.append(
                "        " + " ".join(
                    f"sprite_rom[{row_base + w_idx}] = 32'h{words[w_idx]:08x};"
                    for w_idx in range(6)
                )
            )
    lines += [
        "    end",
        "",
        "    // T0 -> T1 Registered Stage",
        "    reg [31:0] sprite_word_d1;",
        "    reg [2:0]  sub_col_d1;",
        "    reg        cat_hit_d1;",
        "    reg        part_hit_d1;",
        "    reg [23:0] part_rgb_d1;",
        "    reg        bub_hit_d1;",
        "    reg [23:0] bub_rgb_d1;",
        "",
        "    always @(posedge clk or posedge rst) begin",
        "        if (rst) begin",
        "            sprite_word_d1 <= 32'd0;",
        "            sub_col_d1     <= 3'd0;",
        "            cat_hit_d1     <= 1'b0;",
        "            part_hit_d1    <= 1'b0;",
        "            part_rgb_d1    <= 24'd0;",
        "            bub_hit_d1     <= 1'b0;",
        "            bub_rgb_d1     <= 24'd0;",
        "        end else begin",
        "            sprite_word_d1 <= sprite_rom[rom_addr];",
        "            sub_col_d1     <= sp_col[2:0];",
        "            cat_hit_d1     <= cat_hit;",
        "            part_hit_d1    <= part_hit;",
        "            part_rgb_d1    <= part_rgb;",
        "            bub_hit_d1     <= bub_hit;",
        "            bub_rgb_d1     <= bub_rgb;",
        "        end",
        "    end",
        "",
        "    // T1 -> T2 Registered Stage (4-bit 16-color palette decode aligned to panel d2)",
        "    wire [4:0] nibble_shift = {(3'd7 - sub_col_d1), 2'b00};",
        "    wire [3:0] pal_idx      = sprite_word_d1[nibble_shift +: 4];",
        "    reg [23:0] pal_rgb;",
        "    always @* begin",
        "        case (pal_idx)",
    ]
    for p_idx in range(1, 16):
        r, g, b = PALETTE[p_idx]
        lines.append(f"            4'd{p_idx}:{' ' if p_idx < 10 else ''} pal_rgb = 24'h{r:02x}{g:02x}{b:02x};")
    lines += [
        "            default: pal_rgb = 24'd0;",
        "        endcase",
        "    end",
        "",
        "    wire cat_opaque_d1 = cat_hit_d1 && (pal_idx != 4'd0);",
        "",
        "    always @(posedge clk or posedge rst) begin",
        "        if (rst) begin",
        "            cat_pix_valid_d2   <= 1'b0;",
        "            cat_pix_rgb_d2     <= 24'd0;",
        "            bubble_bg_valid_d2 <= 1'b0;",
        "            bubble_bg_rgb_d2   <= 24'd0;",
        "        end else begin",
        "            cat_pix_valid_d2   <= part_hit_d1 || cat_opaque_d1;",
        "            cat_pix_rgb_d2     <= part_hit_d1 ? part_rgb_d1 : pal_rgb;",
        "            bubble_bg_valid_d2 <= bub_hit_d1;",
        "            bubble_bg_rgb_d2   <= bub_rgb_d1;",
        "        end",
        "    end",
        "endmodule",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    root = Path(__file__).parent
    frames_pal = extract_all_frames(root / "cat_reference.jpg")
    render_preview(frames_pal, root / "cat_sprite_sheet.png")
    generate_verilog(frames_pal, root / "src/user_source/hdl_source/OSD/campus_cat_sprite.v")
    print("Generated 48x48 16-color cat_sprite_sheet.png and campus_cat_sprite.v")


if __name__ == "__main__":
    main()
