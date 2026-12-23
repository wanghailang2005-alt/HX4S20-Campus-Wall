# 第三方说明

## 字库

`osd_font_rom.v` 的字形源自 [danchitnis/FPGA-text-overlay](https://github.com/danchitnis/FPGA-text-overlay)，
Copyright (c) 2007 Danial Chitnis，MIT 许可，全文见 [LICENSE.FPGA-text-overlay](LICENSE.FPGA-text-overlay)。
改动：ASCII 重新映射、8×16 行加倍、同步读出，并补充了部分标点。

中文点阵由脚本调用 Windows 宋体渲染得到，字体权利归原权利人。

## 基于开发板例程修改的文件

以下文件由厂商例程修改而来，原始部分的权利归原作者：

- `top_tf_hdmi_audio.v`、`user_control.v`、`video_rgb_to_axis_640x480.v`
- `SD/`：`bmp_read.v`、`frame_fifo_read.v`、`frame_fifo_write.v`、`frame_read_write.v`、`image_transition.v`、`sd_card_bmp.v`、`video_timing_data.v`
- `constraints_source/`：`pin.adc`、`timing.sdc`

## 未包含的工程依赖

- `src/user_source/hdl_source/video_source_test.v`
- `src/user_source/hdl_source/key_remove_shakes.v`
- `src/user_source/hdl_source/hdmi_phy_warpper.v`
- `src/user_source/hdl_source/lane_lvds_10_1.v`
- `src/user_source/hdl_source/hdmi1.4b_transmitter_core/hdmi_1_4b_transmitter_core_wrapper.enc.v`
- `src/user_source/hdl_source/test/i2s_test_tone_gen_pll.v`
- `src/user_source/hdl_source/rom/i2s_rom_player_single_pll_fix64_rom_ip.v`
- `src/user_source/hdl_source/SD/ax_debounce.v`
- `src/user_source/hdl_source/SD/color_bar.v`
- `src/user_source/hdl_source/SD/seg_decoder.v`
- `src/user_source/hdl_source/SD/seg_scan.v`
- `src/user_source/hdl_source/SD/video_define.v`
- `src/user_source/hdl_source/SD/video_delay.v`
- `src/user_source/hdl_source/startup_pulse.v`
- `src/user_source/hdl_source/SD/sd_card_cmd.v`
- `src/user_source/hdl_source/SD/sd_card_sec_read_write.v`
- `src/user_source/hdl_source/SD/sd_card_top.v`
- `src/user_source/hdl_source/SD/spi_master.v`
- `src/user_source/hdl_source/SD/sdram.v`
- `src/user_source/hdl_source/include/global_def.v`
- `src/user_source/hdl_source/include/sdr_as_ram.enc.v`
- `src/user_source/hdl_source/include/sdr_init_ref.enc.v`
- `src/user_source/hdl_source/include/sdr_wrrd.enc.v`
- `src/user_source/constraints_source/edid_debug.cwc`
- `al_ip/PLL_HDMI_AUDIO.ipc`
- `al_ip/PLL.ipc`
- `src/user_source/hdl_source/ip/afifo_16_32_256.ipc`
- `src/user_source/hdl_source/ip/afifo_32_16_256.ipc`
- `src/user_source/hdl_source/ip/sys_pll.ipc`
- `src/user_source/hdl_source/ip/video_pll.ipc`
