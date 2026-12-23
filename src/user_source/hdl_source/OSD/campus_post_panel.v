`timescale 1ns/1ps
module campus_post_panel (
    input wire clk, rst,
    input wire in_de, in_vs,
    input wire [9:0] x,
    input wire [8:0] y,
    input wire [23:0] in_rgb,
    input wire image_valid, auto_play, settings_visible, emergency_mode,
    input wire [2:0] image_index,
    input wire pet_trigger_toggle, cat_enable,
    input wire [23:0] clock_frame,
    input wire [3:0] brightness, contrast,
    input wire [1:0] sub_mode, scroll_speed,
    output reg out_de, out_vs,
    output reg [23:0] out_rgb
);
    localparam [23:0] NAVY=24'h0c1728, SEPARATOR=24'h243955,
                      WHITE=24'hf4f6fa, MUTED=24'h9bb6d5, RED=24'hf84250;

    function [23:0] category_color;
        input [2:0] page;
        begin
            case (page)
                0: category_color=24'hffa719;
                1: category_color=24'h4c9afa;
                2: category_color=24'hf55a63;
                3: category_color=24'hffcf54;
                4: category_color=24'h56c995;
                default: category_color=MUTED;
            endcase
        end
    endfunction

    wire [2:0] current_page = emergency_mode ? 3'd5 : image_index;
    wire [23:0] accent = emergency_mode ? RED : category_color(image_valid ? image_index : 3'd7);
    wire show_settings = settings_visible && !emergency_mode;
    wire qr_hit = !show_settings && (image_valid || emergency_mode) &&
                  x>=492 && x<627 && y>=204 && y<339;
    wire [7:0] qr_x=x-10'd492;
    wire [7:0] qr_y=y-9'd204;
    function [5:0] qr_module;
        input [7:0] offset;
        reg [2:0] remainder;
        reg [7:0] quotient;
        integer bit_index;
        begin
            remainder=0;
            quotient=0;
            for (bit_index=7; bit_index>=0; bit_index=bit_index-1) begin
                remainder={remainder[1:0],offset[bit_index]};
                if (remainder>=3) begin
                    remainder=remainder-3'd3;
                    quotient[bit_index]=1'b1;
                end
            end
            qr_module=quotient[5:0];
        end
    endfunction

    reg prev_vs, prev_auto, prev_emergency;
    reg [2:0] prev_page;
    reg [5:0] phase;
    reg [9:0] progress;
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            prev_vs<=0; prev_auto<=0; prev_emergency<=0;
            prev_page<=7; phase<=0; progress<=0;
        end else begin
            prev_vs<=in_vs;
            if (prev_vs && !in_vs && !in_de) begin
                phase<=phase+1'b1;
                prev_auto<=auto_play;
                prev_emergency<=emergency_mode;
                prev_page<=image_index;
                if (!auto_play || !prev_auto || emergency_mode || prev_emergency || prev_page!=image_index)
                    progress<=0;
                else if (progress<630)
                    progress<=progress+11;
                else
                    progress<=640;
            end
        end
    end

    wire [5:0] xcell=x[9:4];
    wire [4:0] right_slot = xcell-6'd31;
    wire [8:0] nav_y=y-9'd80;
    wire [2:0] nav_page=nav_y[7:5];
    wire [8:0] dot_x=x-10'd512;
    wire [2:0] dot_page=dot_x[6:4];
    wire [9:0] stripe=x+{1'b0,y};
    wire [23:0] glass=24'h09111e + ((in_rgb & 24'hfcfcfc)>>2);
    reg [23:0] background, ink;
    reg draw_text, use_direct;
    reg [7:0] direct_char;
    reg [2:0] page;
    reg [3:0] row, glyph_x, glyph_y;
    reg [5:0] cell_index;
    wire [3:0] level = y<192 ? brightness : contrast;
    integer segment;

    wire bubble_text_req, cat_pix_valid_d2, bubble_bg_valid_d2;
    wire [2:0] bubble_page;
    wire [5:0] bubble_cell;
    wire [3:0] bubble_glyph_y;
    wire [23:0] cat_pix_rgb_d2, bubble_bg_rgb_d2;
    campus_cat_sprite cat (
        .clk(clk), .rst(rst), .in_de(in_de), .in_vs(in_vs), .x(x), .y(y),
        .image_valid(image_valid), .image_index(image_index),
        .emergency_mode(emergency_mode), .settings_visible(show_settings),
        .pet_trigger_toggle(pet_trigger_toggle), .cat_enable(cat_enable), .accent_color(accent),
        .bubble_text_req(bubble_text_req), .bubble_page(bubble_page),
        .bubble_cell(bubble_cell), .bubble_glyph_y(bubble_glyph_y),
        .cat_pix_valid_d2(cat_pix_valid_d2), .cat_pix_rgb_d2(cat_pix_rgb_d2),
        .bubble_bg_valid_d2(bubble_bg_valid_d2), .bubble_bg_rgb_d2(bubble_bg_rgb_d2)
    );

    always @* begin
        background=in_rgb;
        ink=WHITE;
        draw_text=0;
        use_direct=0;
        direct_char=10;
        page=7;
        row=0;
        glyph_x=x[3:0];
        glyph_y=y[3:0];
        cell_index=xcell-6'd1;

        if (y<48) begin
            background=emergency_mode ? 24'h260b14 : NAVY;
            if (y>=46) background=(!auto_play || emergency_mode || x<progress) ? accent : SEPARATOR;
            if (x>=16 && x<368 && y>=4 && y<20) begin
                draw_text=1; glyph_y=y-9'd4;
                if (emergency_mode) begin page=5; row=7; end
            end else if (x>=16 && x<320 && y>=25 && y<41) begin
                draw_text=1; glyph_y=y-9'd25; row=1; ink=MUTED;
                if (emergency_mode) begin page=5; row=8; end
            end else if (x>=400 && x<528 && y>=4 && y<20) begin
                draw_text=1; glyph_y=y-9'd4; use_direct=1;
                case(xcell)
                    25: direct_char={4'd0,clock_frame[23:20]};
                    26: direct_char={4'd0,clock_frame[19:16]};
                    27,30: direct_char=11;
                    28: direct_char={4'd0,clock_frame[15:12]};
                    29: direct_char={4'd0,clock_frame[11:8]};
                    31: direct_char={4'd0,clock_frame[7:4]};
                    32: direct_char={4'd0,clock_frame[3:0]};
                    default: direct_char=10;
                endcase
            end else if (x>=448 && x<528 && y>=25 && y<41) begin
                draw_text=1; glyph_y=y-9'd25; row=auto_play ? 5 : 6;
                cell_index=xcell-6'd28; ink=MUTED;
                if (emergency_mode) begin page=5; row=9; ink=WHITE; end
            end else if (x>=432 && x<441 && y>=28 && y<37) begin
                background=phase[5] ? accent : (phase[4] ? 24'h526681 : 24'h3a4e67);
            end else if (x>=544 && x<632 && y>=10 && y<36) begin
                background=emergency_mode ? 24'h69212a : 24'h182d4a;
                if (x>=544 && x<624 && y>=16 && y<32) begin
                    draw_text=1; use_direct=1;
                    if (emergency_mode) begin
                        case(xcell)
                            34: direct_char=13; // A
                            35: direct_char=14; // L
                            36: direct_char=15; // E
                            37: direct_char=16; // R
                            default: direct_char=17; // T
                        endcase
                    end else begin
                        case(xcell)
                            34,37: direct_char=0;
                            35: direct_char=image_valid ? {5'd0,image_index}+8'd1 : 8'd0;
                            36: direct_char=12; // /
                            default: direct_char=5;
                        endcase
                    end
                end
            end
        end else if (y<376 && x<480) begin
            if (emergency_mode) begin
                background=(y<63 || y>=354) ?
                    (stripe[4] ? 24'h861d29 : 24'h2c1019) : 24'h210a11;
                page=5;
                if (x>=144 && x<336 && y>=112 && y<144) begin
                    draw_text=1; row=0; ink=24'hff727a;
                    cell_index=(x-10'd144)>>5;
                    glyph_x=x[4:1]-4'd8; glyph_y=y[4:1]-4'd8;
                end else if (x>=64 && x<416 && y>=176 && y<208) begin
                    draw_text=1; row=1; cell_index=(x-10'd64)>>5;
                    glyph_x=x[4:1]; glyph_y=y[4:1]-4'd8;
                end else if (x>=96 && x<448 && y>=224 && y<240) begin
                    draw_text=1; row=6; cell_index=xcell-6'd6;
                end
            end else begin
                if (x==0 || x==479 || y==48 || y==375) background=accent;
                if (image_valid && x>=12 && x<86 && y>=59 && y<86) begin
                    if (x>=84 || y>=84) background=24'h0a1322;
                    else if (!((x==12 || x==83) && (y==59 || y==83))) background=accent;
                    if (x>=16 && x<80 && y>=64 && y<80) begin
                        draw_text=1; page=image_index; row=0; ink=NAVY;
                    end
                end
                if (y>=346 && y<375 && x>0 && x<479) begin
                    background=x<5 ? accent : glass;
                    if (image_valid && x>=16 && y>=352 && y<368) begin
                        draw_text=1; page=image_index; row=6;
                    end
                end
            end
        end else if (y<376) begin
            background=x==480 ? SEPARATOR : (emergency_mode ? 24'h260b14 : NAVY);
            cell_index={1'b0,right_slot};
            if (show_settings) begin
                page=6;
                if (x>=496 && x<640) begin
                    if (y>=64 && y<80) begin draw_text=1; row=0; end
                    if (y>=112 && y<128) begin draw_text=1; row=1; end
                    if (y>=192 && y<208) begin draw_text=1; row=2; end
                    if (y>=272 && y<288) begin draw_text=1; row=3; ink=MUTED; end
                    if (y>=304 && y<320) begin draw_text=1; row=4; ink=MUTED; end
                    if (x>=592 && y>=272 && y<288) begin
                        row=4'd5+{2'd0,sub_mode}; cell_index=xcell-6'd37; ink=WHITE;
                    end
                    if (x>=592 && y>=304 && y<320) begin
                        row=4'd9+{2'd0,scroll_speed}; cell_index=xcell-6'd37; ink=WHITE;
                    end
                end
                if ((y>=136 && y<148) || (y>=216 && y<228)) begin
                    for(segment=0;segment<10;segment=segment+1)
                        if (x>=496+12*segment && x<506+12*segment)
                            background=segment<level ? accent : SEPARATOR;
                end
            end else begin
                if (x>=496 && x<640 && y>=56 && y<72) begin
                    draw_text=1; glyph_y=y-9'd56; row=2; ink=MUTED;
                    if (emergency_mode) begin page=5; row=0; ink=WHITE; end
                end
                if (!emergency_mode && y>=80 && y<192) begin
                    // Five 20-pixel rows, with an aligned text baseline in each.
                    for(segment=0;segment<5;segment=segment+1) begin
                        if (y>=80+20*segment && y<100+20*segment) begin
                            if (x>=486 && x<636 && image_valid && image_index==segment)
                                background=x<489 ? accent : 24'h182d4a;
                            if (x>=490 && x<494 && y>=87+20*segment && y<91+20*segment)
                                background=category_color(segment[2:0]);
                            if (x>=496 && x<640 && y>=82+20*segment && y<98+20*segment) begin
                                draw_text=1; page=segment[2:0]; row=3;
                                glyph_y=y-(82+20*segment);
                                ink=(image_valid && image_index==segment) ? WHITE : MUTED;
                            end
                        end
                    end
                end else if (emergency_mode && x>=496 && x<640) begin
                    page=5; ink=24'hff9e9e;
                    if (y>=96 && y<112) begin draw_text=1; row=3; end
                    if (y>=128 && y<144) begin draw_text=1; row=10; end
                end
                if (x>=496 && x<640 && y>=340 && y<372 && (image_valid || emergency_mode)) begin
                    draw_text=1; page=current_page; row=y<356 ? 4 : 5;
                    glyph_y=y-9'd340; ink=MUTED;
                end
                if (!emergency_mode && y>=372 && y<375 && x>=512 && x<592 &&
                    dot_x[3:0] < ((image_valid && dot_page==image_index) ? 12 : 5))
                    background=(image_valid && dot_page==image_index) ? accent : SEPARATOR;
            end
        end else if (y<416) begin
            background=y==376 ? SEPARATOR : (emergency_mode ? 24'h260b14 : NAVY);
            if (x>=16 && x<20 && y>=384 && y<408) background=accent;
            if ((image_valid || emergency_mode) && y>=384 && y<400 && x>=32 && x<640) begin
                draw_text=1; page=current_page; row=1; cell_index=xcell-6'd2;
                if (x>=448) begin row=2; cell_index=xcell-6'd28; ink=MUTED; end
            end
        end
        if (bubble_text_req) begin
            draw_text=1'b1;
            use_direct=1'b0;
            page=bubble_page;
            row=(bubble_page==3'd5) ? 4'd11 : 4'd7;
            cell_index=bubble_cell;
            glyph_x=x[3:0];
            glyph_y=bubble_glyph_y;
            ink=WHITE;
        end
    end

    wire [7:0] char_id;
    wire [15:0] glyph_pixels;
    wire [44:0] qr_pixels;
    reg [11:0] glyph_address;
    reg [2:0] qr_page_d1;
    reg [5:0] qr_row_d1, qr_col_d1, qr_col_d2;
    campus_post_rom rom (
        .clk(clk), .page(page), .row(row), .cell_index(cell_index), .char_id(char_id),
        .glyph_address(glyph_address), .glyph_pixels(glyph_pixels),
        .qr_page(qr_page_d1), .qr_row(qr_row_d1), .qr_pixels(qr_pixels)
    );

    reg [3:0] glyph_x_d1, glyph_x_d2;
    reg [23:0] bg_d1,bg_d2,ink_d1,ink_d2;
    reg text_d1,text_d2,qr_d1,qr_d2,de_d1,de_d2,vs_d1,vs_d2;
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            {de_d1,de_d2,vs_d1,vs_d2,text_d1,text_d2,qr_d1,qr_d2}<=0;
            {glyph_address,glyph_x_d1,glyph_x_d2,qr_page_d1,qr_row_d1,qr_col_d1,qr_col_d2}<=0;
            {bg_d1,bg_d2,ink_d1,ink_d2}<=0;
            {out_de,out_vs,out_rgb}<=0;
        end else begin
            {de_d1,vs_d1,text_d1,qr_d1} <= {in_de,in_vs,draw_text,qr_hit};
            {de_d2,vs_d2,text_d2,qr_d2} <= {de_d1,vs_d1,text_d1,qr_d1};
            glyph_address <= {use_direct ? direct_char : char_id,glyph_y};
            glyph_x_d1<=glyph_x; glyph_x_d2<=glyph_x_d1;
            qr_page_d1<=current_page;
            qr_row_d1<=qr_module(qr_y); qr_col_d1<=qr_module(qr_x); qr_col_d2<=qr_col_d1;
            bg_d1<=background; bg_d2<=bg_d1; ink_d1<=ink; ink_d2<=ink_d1;
            {out_de,out_vs}<={de_d2,vs_d2};
            if (!de_d2) out_rgb<=24'd0;
            else if (qr_d2) out_rgb<=qr_pixels[6'd44-qr_col_d2] ? 24'd0 : 24'hffffff;
            else if (cat_pix_valid_d2) out_rgb<=cat_pix_rgb_d2;
            else if (text_d2 && glyph_pixels[4'd15-glyph_x_d2]) out_rgb<=ink_d2;
            else if (bubble_bg_valid_d2) out_rgb<=bubble_bg_rgb_d2;
            else out_rgb<=bg_d2;
        end
    end
endmodule
