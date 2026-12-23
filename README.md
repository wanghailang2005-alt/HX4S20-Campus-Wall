# HX4S20 校园墙

基于安路 EG4S20（康芯 HX4S20C 开发板）的校园信息展示屏：从 TF 卡读取图片，经 SDRAM 缓存后由 HDMI 输出 640×480 画面，并叠加栏目信息、二维码、双语滚动字幕和一只硬件像素猫。

> 学生课程／竞赛演示项目，非任何学校的官方发布系统。学校名称和公告均为虚构示例，二维码指向 example.com 占位地址。

![六个页面的仿真画面](docs/images/pages.png)

仿真用渐变图代替 TF 卡图片。

## 功能

- 五个栏目：失物招领、校园新闻、校园反诈、获奖展示、校园地图，另有紧急插播页
- 每页独立的标题、二维码、主题色和中英文滚动字幕
- 48×48、16 色像素猫：行走、坐下、睡觉、跳跃、炸毛，带气泡台词
- 图片转场、缩放、亮度与对比度调节

## 操作

| 操作 | 作用 |
|---|---|
| `key1` | 下一张图片 |
| `key2` | 自动轮播 |
| SW=`0001` + K3 | 文字显示模式 |
| SW=`0010` + K3 | 字幕速度 |
| SW=`0011` + K3 | 字幕方向 |
| SW=`0100` + K3 | 逗猫 |
| SW=`0101` + K3 | 显示／隐藏校猫 |
| SW=`1000` | 紧急插播（拨到即生效） |
| SW=`1010` / `1011` + K3 | 亮度／对比度 |
| SW=`1100` + K3 | 字幕语言 |

SW 按 SW4 SW3 SW2 SW1 排列。`user_control.v` 文件头关于 `0110`、`0111`、`1000` 的注释是旧版说明，以上表为准。

## 目录

| 路径 | 内容 |
|---|---|
| `src/user_source/hdl_source/top_tf_hdmi_audio.v` | 顶层 |
| `src/user_source/hdl_source/OSD/` | 信息面板、文字与二维码 ROM、像素猫、字幕 |
| `src/user_source/hdl_source/SD/` | 图片读取、缩放、转场、帧缓存 |
| `src/user_source/constraints_source/` | 引脚与时序约束 |
| `generate_post_rom.py` | 修改栏目文字后重新生成 `campus_post_rom.v` |
| `captions.json`、`generate_captions.py` | 滚动字幕内容及其生成脚本 |
| `sim/` | 面板仿真 |

## 仿真

需要 Python 3 和 Icarus Verilog（也可用 ModelSim，本仓库的源码已在 ModelSim SE-64 中通过）：

```sh
cd sim
python make_poster.py
iverilog -g2012 -o panel.vvp -s tb_post_panel tb_post_panel.sv ../src/user_source/hdl_source/OSD/*.v
vvp panel.vvp
```

结尾出现 `PASS` 即通过，并生成若干 `.ppm` 画面。

## 重新生成文字

需要 Windows 自带的宋体，以及 `pip install pillow reportlab`：

```sh
python generate_post_rom.py   # 栏目文字、气泡台词、二维码
python generate_captions.py   # 滚动字幕
```

`generate_cat_sprite.py` 依赖的参考图未公开，仅供查看算法。

## 综合结果

Tang Dynasty 布线后：LUT 12651/19600，BRAM9K 48/64，DSP 19/29；建立时间余量 0.145 ns，保持时间余量 0.024 ns，无违例。开发者已完成上板验证。以上结果来自文字替换前的完整工程；本仓库的示例文字版只做过面板仿真，未重新综合和上板。

## 不能直接综合

厂商 IP、加密核、TD 工程、位流和展示图片没有包含在内，**只克隆本仓库无法生成位流**。缺少的文件见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)，需从开发板厂商的合法渠道取得。

## 许可

作者自己编写的部分采用 [MIT 许可证](LICENSE)。以下内容不在其范围内，权利归各自权利人，详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)：

- 由开发板厂商例程修改而来的文件中的原始部分
- 第三方英文字库（另有 MIT 许可）和由宋体渲染的中文点阵
