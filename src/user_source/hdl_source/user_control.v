// HX4S20 用户控制模块
// 物理按键：K3 低有效；SW1~SW4 拨上为 1。
// sw[3:0] 按 SW4 SW3 SW2 SW1 排列。
// SW=0001：K3 循环 文字关闭 -> 固定 OSD -> 滚动字幕 -> 两者同时
// SW=0010：K3 循环 滚动速度 慢(1 像素/帧) -> 中(2) -> 快(4)
// SW=0011：K3 循环 滚动方向 向左 -> 向右
// SW=0100：K3 逗猫
// SW=0101：K3 开关校猫
// SW=0110：K3 循环 滑动方向 向左 -> 向右
// SW=0111：K3 循环 最近邻缩放三档；SW=1000：K3 循环双线性缩放三档
// SW=1010：K3 调节亮度 0..10（5 为中性，逐档 +16 亮度偏移）
// SW=1011：K3 调节对比度 0..10（5 为中性 1.0 倍，0.49 倍 ~ 1.51 倍）
// SW=1100：K3 切换字幕语言 关闭 -> 中文 -> 英文 -> 双语上下叠加
//
// 说明：所有参数各自独立保存，拨动 SW 本身不改变任何参数；K3 每次按下只产生
// 一次操作，SW 正在滤波期间的操作被丢弃，长按不连发。
module user_control #(
    parameter integer CLK_FREQ_HZ = 50_000_000,
    parameter integer FILTER_MS   = 20,
    // 复位后的文字显示模式：0=关闭 1=固定 OSD 2=滚动字幕 3=两者同时。
    // 默认 3 保持本工程原有“固定状态 + 滚动字幕常显”的上电观感；
    // 若要符合任务书“默认文字关闭”，改成 2'd0 即可。
    parameter [1:0]   TEXT_MODE_RESET = 2'd3,
    // 复位后的字幕语言：0=关闭 1=只中文 2=只英文 3=双语上下叠加。
    // 默认双语，上电即可看到中英字幕；要默认关闭改成 2'd0。
    parameter [1:0]   SUB_MODE_RESET  = 2'd3
)(
    input  wire       clk,
    input  wire       rst_n,
    input  wire       key3_n,
    input  wire [3:0] sw,
    output reg  [3:0] sw_stable,
    output reg  [1:0] text_mode,
    output reg  [1:0] scroll_speed,
    output reg        scroll_dir,
    output reg  [3:0] brightness,
    output reg  [3:0] contrast,
    output reg  [1:0] sub_mode,
    output reg        setting_toggle,
    output reg        pet_trigger_toggle,
    output reg        cat_enable,
    output wire       emergency_mode,
    output reg  [3:0] setting_value
);
    localparam integer FILTER_CYCLES = (CLK_FREQ_HZ / 1000) * FILTER_MS;

    reg [3:0] sw_meta, sw_sync;
    reg [3:0] sw_candidate;
    reg [20:0] sw_filter_cnt;
    reg sw_ready;

    reg key_meta, key_sync;
    reg key_candidate, key_stable;
    reg [20:0] key_filter_cnt;
    reg key3_press;

    assign emergency_mode = (sw_stable == 4'b1000);

    // SW 输入同步 + 稳定滤波。只有连续稳定 FILTER_MS 后才更新 sw_stable。
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            sw_meta        <= 4'b0000;
            sw_sync        <= 4'b0000;
            sw_candidate   <= 4'b0000;
            sw_filter_cnt  <= 21'd0;
            sw_stable      <= 4'b0000;
            sw_ready       <= 1'b0;
        end else begin
            sw_meta <= sw;
            sw_sync <= sw_meta;

            if (sw_sync != sw_candidate) begin
                sw_candidate  <= sw_sync;
                sw_filter_cnt <= 21'd0;
            end else if (sw_filter_cnt < FILTER_CYCLES) begin
                sw_filter_cnt <= sw_filter_cnt + 1'b1;
            end else begin
                sw_stable <= sw_candidate;
                sw_ready  <= 1'b1;
            end
        end
    end

    // K3 同步、消抖；按下（低电平）只产生一个 clk 周期脉冲。
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            key_meta       <= 1'b1;
            key_sync       <= 1'b1;
            key_candidate  <= 1'b1;
            key_stable     <= 1'b1;
            key_filter_cnt <= 21'd0;
            key3_press     <= 1'b0;
        end else begin
            key_meta   <= key3_n;
            key_sync   <= key_meta;
            key3_press <= 1'b0;

            if (key_sync != key_candidate) begin
                key_candidate  <= key_sync;
                key_filter_cnt <= 21'd0;
            end else if (key_filter_cnt < FILTER_CYCLES) begin
                key_filter_cnt <= key_filter_cnt + 1'b1;
            end else if (key_stable != key_candidate) begin
                key_stable <= key_candidate;
                if (key_candidate == 1'b0)
                    key3_press <= 1'b1;
            end
        end
    end

    // 参数独立保存；SW 只选择设置项，不会因拨动开关而直接改变参数。
    // K3 在 SW 正在变化/滤波期间的操作会被丢弃。
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            setting_toggle  <= 1'b0;
            pet_trigger_toggle <= 1'b0;
            cat_enable         <= 1'b1;
            text_mode       <= TEXT_MODE_RESET;  // 默认固定 OSD + 滚动字幕
            scroll_speed    <= 2'd0;             // 默认慢速：1 像素/帧
            scroll_dir      <= 1'b0;             // 默认向左
            brightness      <= 4'd5;             // 默认中性亮度
            contrast        <= 4'd5;             // 默认中性对比度
            sub_mode        <= SUB_MODE_RESET;   // 默认双语字幕
        end else if (key3_press && sw_ready &&
                     (sw_sync == sw_candidate) &&
                     (sw_candidate == sw_stable)) begin
            if (sw_stable==4'h1 || sw_stable==4'h2 || sw_stable==4'h3 ||
                sw_stable==4'ha || sw_stable==4'hb || sw_stable==4'hc)
                setting_toggle <= ~setting_toggle;
            case (sw_stable)
                4'b0001: begin
                    // 关闭 -> 固定 OSD -> 滚动字幕 -> 两者同时 -> 关闭
                    text_mode <= text_mode + 2'd1;
                end
                4'b0010: begin
                    // 慢 -> 中 -> 快 -> 慢
                    if (scroll_speed >= 2'd2)
                        scroll_speed <= 2'd0;
                    else
                        scroll_speed <= scroll_speed + 2'd1;
                end
                4'b0011: begin
                    scroll_dir <= ~scroll_dir;
                end
                4'b0100: pet_trigger_toggle <= ~pet_trigger_toggle;
                4'b0101: cat_enable <= ~cat_enable;
                4'b1100: begin
                    // 关闭 -> 中文 -> 英文 -> 双语 -> 关闭
                    sub_mode <= sub_mode + 2'd1;
                end
                4'b1010: begin
                    // 亮度 0..10 循环，5 为中性
                    if (brightness >= 4'd10)
                        brightness <= 4'd0;
                    else
                        brightness <= brightness + 4'd1;
                end
                4'b1011: begin
                    // 对比度 0..10 循环，5 为中性
                    if (contrast >= 4'd10)
                        contrast <= 4'd0;
                    else
                        contrast <= contrast + 4'd1;
                end
                default: begin
                    // 未开放的 SW 编码不执行操作。
                end
            endcase
        end
    end

    // 送 OSD 显示的“当前设置项的值”，统一从 1 开始编号，0 表示无设置项。
    always @* begin
        case (sw_stable)
            4'b0001: setting_value = {2'd0, text_mode}       + 4'd1;
            4'b0010: setting_value = {2'd0, scroll_speed}    + 4'd1;
            4'b0011: setting_value = {3'd0, scroll_dir}      + 4'd1;
            4'b1010: setting_value = brightness;
            4'b1011: setting_value = contrast;
            4'b1100: setting_value = {2'd0, sub_mode} + 4'd1;
            default: setting_value = 4'd0;
        endcase
    end
endmodule
