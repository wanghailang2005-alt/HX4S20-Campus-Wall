`timescale 1ns/1ps
module tb_post_panel;
    reg clk=0, rst=1, de=0, vs=0;
    always #5 clk=~clk;
    reg [9:0] x=0;
    reg [8:0] y=0;
    reg [2:0] page=0;
    reg emergency=0, settings=0, auto_play=0;
    reg pet_trigger_toggle=0, cat_enable=1;
    reg [1:0] sub_mode=3;
    wire [23:0] clock_frame;
    reg [23:0] image [0:307199];
    reg [23:0] rgb=0;
    wire osd_de, osd_vs, out_de, out_vs;
    wire [9:0] osd_x;
    wire [8:0] osd_y;
    wire [23:0] osd_rgb, out_rgb;
    osd_overlay osd (
        .clk(clk),.rst(rst),.enable(1'b1),.compact_layout(1'b1),
        .scale_mode(2'd1),.interpolation(1'b1),.transition_mode(3'd0),
        .image_valid(1'b1),.image_index(page),.auto_play(auto_play),
        .sw_code(4'd0),.setting_value(4'd0),.brightness(4'd5),.contrast(4'd5),
        .emergency_mode(emergency),.clock_frame(clock_frame),.sub_mode(sub_mode),.text_mode(2'd0),.scroll_speed(2'd0),.scroll_dir(1'b0),
        .in_rgb(rgb),.in_de(de),.in_hs(1'b0),.in_vs(vs),.in_x(x),.in_y(y),
        .out_rgb(osd_rgb),.out_de(osd_de),.out_hs(),.out_vs(osd_vs),
        .out_x(osd_x),.out_y(osd_y)
    );
    campus_post_panel panel (
        .clk(clk),.rst(rst),.in_de(osd_de),.in_vs(osd_vs),.x(osd_x),.y(osd_y),
        .in_rgb(osd_rgb),.image_valid(1'b1),.auto_play(auto_play),
        .settings_visible(settings),.image_index(page),.emergency_mode(emergency),
        .pet_trigger_toggle(pet_trigger_toggle),.cat_enable(cat_enable),
        .clock_frame(clock_frame),.brightness(4'd5),.contrast(4'd7),
        .sub_mode(sub_mode),.scroll_speed(2'd0),
        .out_de(out_de),.out_vs(out_vs),.out_rgb(out_rgb)
    );
    integer xx, yy, written=0, fd, p, q, qr_x, qr_y;
    integer cat_start_x, hearts=0;
    integer bubble_white [0:5];
    reg check_bubble=0;
    integer emergency_zh=0, emergency_en=0;
    reg [31:0] qr_hash [0:5];
    reg [5:0] de_history=0, vs_history=0;
    reg capture=0;
    reg [23:0] expected_accent [0:4];
    always @(posedge clk) begin
        de_history={de_history[4:0],de};
        vs_history={vs_history[4:0],vs};
        #1;
        if (!rst && ({out_vs,out_de} !== {vs_history[5],de_history[5]}))
            $fatal(1,"Six-stage video alignment");
        if (!rst && capture && out_de) begin
            $fwrite(fd,"%c%c%c",out_rgb[23:16],out_rgb[15:8],out_rgb[7:0]);
            if (out_rgb===24'hffe5e5) emergency_zh=emergency_zh+1;
            if (out_rgb===24'hff9e9e && written>=456*640) emergency_en=emergency_en+1;
            if (out_rgb===24'hff5c8a) hearts=hearts+1;
            if (check_bubble && out_rgb===24'hf4f6fa &&
                written%640>=panel.cat.text_x0 && written%640<panel.cat.text_x0+96 &&
                written/640>=panel.cat.text_y0 && written/640<panel.cat.text_y0+16)
                bubble_white[(written%640-panel.cat.text_x0)/16]++;
            written=written+1;
        end
    end
    task frame_boundary;
        begin
            @(negedge clk); de=0; vs=1;
            repeat(8) @(negedge clk);
            vs=0;
            repeat(8) @(negedge clk);
        end
    endtask

    task sample_pixel(input integer px, input integer py);
        begin
            @(negedge clk); x=px; y=py; rgb=24'hf0e0d0; de=1;
            repeat(6) @(negedge clk);
        end
    endtask

    task render_frame(input string name);
        begin
            @(negedge clk); de=0;
            repeat(8) @(negedge clk);
            written=0;
            fd=$fopen(name,"wb");
            if (!fd) $fatal(1,"Cannot write %s",name);
            $fwrite(fd,"P6\n640 480\n255\n");
            capture=1;
            for (yy=0; yy<480; yy=yy+1) begin
                for (xx=0; xx<640; xx=xx+1) begin
                    @(negedge clk);
                    x=xx; y=yy; rgb=image[yy*640+xx]; de=1;
                end
                @(negedge clk); de=0;
                repeat(2) @(negedge clk);
            end
            repeat(8) @(negedge clk);
            capture=0;
            $fclose(fd);
            if (written!=307200) $fatal(1,"Unexpected active pixel count %0d",written);
        end
    endtask

    task render_cat_bubble(input string name);
        integer cell_num;
        begin
            for (cell_num=0; cell_num<6; cell_num=cell_num+1)
                bubble_white[cell_num]=0;
            check_bubble=1;
            render_frame(name);
            check_bubble=0;
            for (cell_num=0; cell_num<6; cell_num=cell_num+1)
                if (bubble_white[cell_num]==0)
                    $fatal(1,"Missing bubble glyph %0d in %s",cell_num,name);
        end
    endtask

    initial begin
        expected_accent[0]=24'hffa719; expected_accent[1]=24'h4c9afa;
        expected_accent[2]=24'hf55a63; expected_accent[3]=24'hffcf54;
        expected_accent[4]=24'h56c995;
        $readmemh("poster.hex",image);
        repeat(8) @(negedge clk);
        rst=0;
        frame_boundary();
        cat_start_x=panel.cat.cat_x;
        repeat(12) frame_boundary();
        if (panel.cat.cat_x==cat_start_x) $fatal(1,"Cat did not walk");
        render_cat_bubble("cat_walk.ppm");
        @(negedge clk); page=1;
        frame_boundary();
        if (panel.cat.cat_state!==3'd3 || panel.cat.bubble_page!==3'd1)
            $fatal(1,"Page change did not trigger the cat jump and new dialogue");
        render_cat_bubble("cat_page_jump.ppm");
        @(negedge clk); pet_trigger_toggle=1;
        frame_boundary();
        hearts=0;
        render_cat_bubble("cat_heart.ppm");
        if (hearts==0) $fatal(1,"Pet command did not render pink hearts");
        @(negedge clk); cat_enable=0;
        sample_pixel(panel.cat.cat_x+12,325);
        if (panel.cat_pix_valid_d2 || panel.bubble_bg_valid_d2 || panel.bubble_text_req)
            $fatal(1,"Disabled cat still renders");
        @(negedge clk); cat_enable=1;
        for (p=0; p<6; p=p+1) begin
            @(negedge clk); de=0; emergency=p==5;
            page=p==5 ? 3'd4 : p[2:0];
            if (p!=0 && p<5 && osd.zh_pos==0) $fatal(1,"Caption offset lost before page switch");
            frame_boundary();
            // The initial pause counts down at the testbench's frame edge.
            if (osd.zh_pos!==osd.zh_trip || osd.en_pos!==osd.en_trip)
                $fatal(1,"Page switch did not reset both caption offsets");
            sample_pixel(0,47);
            if (out_rgb!==(emergency ? 24'hf84250 : expected_accent[p]))
                $fatal(1,"Wrong page accent %0d",p);
            qr_hash[p]=32'h811c9dc5;
            for (qr_y=0; qr_y<45; qr_y=qr_y+1)
                for (qr_x=0; qr_x<45; qr_x=qr_x+1) begin
                    sample_pixel(493+3*qr_x,205+3*qr_y);
                    if (out_rgb!==24'h000000 && out_rgb!==24'hffffff)
                        $fatal(1,"Invalid QR pixel page %0d",p);
                    qr_hash[p]=(qr_hash[p] ^ {31'd0,out_rgb[0]})*32'd16777619;
                end
            for (q=0; q<p; q=q+1)
                if (qr_hash[p]==qr_hash[q]) $fatal(1,"Duplicate QR content");
        end
        @(negedge clk); de=0; settings=1; sub_mode=0;
        frame_boundary();
        if (panel.cat.cat_state!==3'd4 || panel.cat.bubble_page!==3'd5)
            $fatal(1,"Emergency did not select the alert sprite and dialogue");
        repeat(48) frame_boundary();
        sample_pixel(panel.cat.part_x0+2,panel.cat.part_y0+6);
        if (out_rgb!==24'hfcd848)
            $fatal(1,"Missing gold emergency particle at the HDMI-facing pixel output");
        render_cat_bubble("cat_emergency.ppm");
        if (emergency_zh==0 || emergency_en==0) $fatal(1,"Emergency did not force bilingual captions");
        @(negedge clk); emergency=0; page=0;
        frame_boundary();
        sample_pixel(497,140);
        if (out_rgb!==24'hffa719) $fatal(1,"Brightness segments missing");
        sample_pixel(558,140);
        if (out_rgb!==24'h243955) $fatal(1,"Wrong brightness fill");
        sample_pixel(550,235);
        if (out_rgb!==24'h0c1728) $fatal(1,"QR or legacy settings visible through settings");
        @(negedge clk); de=0;
        render_frame("cat_settings.ppm");
        $display("PASS six-stage DE/VS, six themes and QR matrices, caption reset and emergency override, settings segments, cat walking, jumping, dialogue, heart, alert and disable");
        $finish;
    end
endmodule
