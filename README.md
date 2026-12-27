# JK FPGA · SO-DIMM 260

**当前为第 14 版定稿，69.6 × 45 mm，2026-12-26 起暂时归档。原理图已画完，元件已就位，自动试布没布通，禁止投板。自定义 5 V 接口，严禁插入电脑内存槽。**

[设计要求](docs/requirements.md)　·　[离线阅读版](docs/requirements.html)　·　[进度与交接记录](design/README.md)　·　[原理图](design/kicad/JK14.pdf)　·　[步骤清单](design/next-steps.md)　·　[可移动布局](design/JK-FPGA-layout.html)　·　[清单](design/bom.csv)

![第 14 版双面布局](design/pair.png)

## 以下为 A0 历史工程

`hardware/`、`fpga/`、`firmware/`、`power/`、`sourcing/` 和 `docs/` 中的其他文件都属于 A0，尺寸、引脚、供电和接口与第 14 版不同，不能混用。

**A0 工程试排，禁止投板。自定义 5 V 接口，严禁插入电脑内存槽。** 当前以 LFE5U-25F-6BG381C 和 ESP32-S31-WROOM-1U-N16R16V 为目标，已经核对主要器件、引脚和开发工具，开始验证硬件连接与两端示例。底板只规定接口，不设计底板。

[原始批准计划](DDR4%20SO-DIMM%20外形的%20FPGA%20开发板.md)　·　[KiCad 工程](hardware/kicad/JK-A0.kicad_pro)　·　[原理图 PDF](docs/interface-A0.pdf)　·　[交互式引脚查询](docs/pinout.html)　·　[验证记录与待测用例](docs/verification.md)

![双面试排](hardware/mechanical/floorplan.svg)

## 项目进度

| 阶段 | 可以检查的成果 | 还需完成 |
| --- | --- | --- |
| 1　选型与机械 | [候选清单及出处](sourcing/candidates.csv)、[机械尺寸与剖面](docs/mechanical.md)、双端最小工程实编译 | 核实 J6 载流、U105 冷启动和电流通告、供货、接插件样品与净空。暂取 69.6 × 72 mm，板厚 1.2 mm |
| 2　引脚 | [260 触点表](hardware/edge.csv)、[FPGA 381 球](fpga/pins.csv)、[S31 模组 64 脚](firmware/esp32s31-pins.csv)、[SDRAM 54 球](fpga/sdram_pins.csv) | 按实际走线、差分标准、时序与上电条件复核后冻结 |
| 3　电源和切换 | [供电路径与时序要求](power/README.md)、[预算](power/budget.md)、[切换表](power/switch_pinmap.csv) | 验证充放电、默认关断、跨域漏电、无缝切换、关机储能及 720 小时保持 |
| 4　原理图 | [KiCad 网络草稿](hardware/kicad/JK-A0.kicad_sch)，已放置 U1、U2、U3、J7、TP1～8、隔离开关、上拉、旁路与 LED 或门 | 电源及使能生成、配置和时钟、全部外围、保护、去耦与电气规则尚未完成 |
| 5　PCB | [插接区和封装试排](hardware/kicad/JK-A0.kicad_pcb)、[项目封装](hardware/kicad/JK.pretty) | Fab 图层的矩形为占区。未完成层叠、布线、全装配干涉及制造复核 |
| 6　示例 | [ECP5 四个示例](docs/ecp5.md)、[S31 两分区诊断与可选回环](docs/esp32-s31.md) | 完成有线和网页 JTAG、启动与掉电处理、TF/USB/音频转发及采集联调。当前 programmer 镜像只做诊断 |
| 7　发布与验收 | [测试项目与前提](docs/verification.md) | 当前生产检查明确失败，未生成 Gerber、贴片包或生产 BOM。无实物测试 |

## 如何核对接口

用浏览器直接打开 [pinout.html](docs/pinout.html)，无外部服务依赖。可按脚号、网络名、U1 球位、U2 模组脚及复用功能查找，切换底板或独立模式，跳到配对触点。触点方向相对核心板，正面为奇数脚。金手指的 USB 数据负端和正端分别在 19、21。15 为唯一低有效底板识别输入，底板仅无源接地。识别逻辑和供电有效检测仍需硬件实现。

| 分类 | 触点数 | 使用条件 |
| --- | ---: | --- |
| ECP5 直接扩展 | 119 | 59 组物理配对及 1 个单端，暂按 3.3 V。未供电或重配置时底板禁止驱动 |
| ESP32-S31 选路 | 17 | USB HS、角色与 VBUS 有效、双 I²C、I²S、UART0、BOOT、EN。TF 独占，10 线 PARLIO 板内使用 |
| 共享人机接口 | 9 | 6 路输入、3 路硬件 OR 后的 LED 输出，底板模式全部转出 |
| ECP5 JTAG | 4 | 独立时由 S31 接管，底板模式隔离 S31。TDO 相对 FPGA 为输出 |
| ADC | 8 | 230、234、238、242、246、250、254、258，分别与 TP1～8 同网。外部目标 0～3.3 V，模拟前端未定 |
| 底板识别 | 1 | 识别脚低有效。内部 BASE_ID 为经确认和反相后的高有效信号 |
| 5 V 输入与地 | 8 + 94 | 无 3.3 V 输出。供电资格及载流要求见电源说明 |
| 合计 | 260 | 均为预分配，尚未冻结 |

## 工程复查

从仓库根目录执行。表格检查使用 Python 3.9 以上标准库。FPGA 另需 OSS CAD Suite，固件完整构建方式见两端说明。KiCad 通过命令行读取实际工程并导出网表，原理图符号按封装关联采用被动引脚。未做驱动类型签核。

```sh
python3 tools/check.py
python3 tools/check.py --cad
make -C fpga check
python3 firmware/check_images.py
python3 tools/check.py --release
```

第四条需要先构建两个 S31 分区。最后一条在 A0 应返回非零，能检测 J6 实测材料缺失、未接标签或未布线，不能替代制造评审。完整检查报告写在本机 build 目录。当前 1174 个唯一引脚的 KiCad 网表与数据源一致，板与图未报网络差异。已复核每颗开关的 OE# 上拉，不代表使能逻辑已实现。

- 试排使用 KiCad 10.0.9。若未装在默认位置，可令 KICAD_CLI 指向 kicad-cli 的绝对路径。工具使用工程内隔离配置。原生工程可直接用 KiCad 打开。
- 修改引脚或候选表后，依次执行 `python3 tools/interfaces.py`、`python3 tools/layout.py`、`python3 tools/section.py` 与 `python3 tools/sources.py`。更改开关分配时同步运行 power 目录中的生成器。
- 在新目录执行 `python3 tools/cad.py build/review` 可对比生成结果。脚本遇到不同的现有文件会停止，保留手工设计。确认差异后再更新 KiCad 文件和 PDF。
- 本机 .tools、build 和固件构建目录均忽略。ESP-IDF 的独立工具和 KiCad 镜像未加入 Git。仓库没有全局安装脚本。

### 本次检查的工具版本

原理图和 PCB 使用 KiCad 10.0.9。S31 使用 ESP-IDF v6.1.1。FPGA 使用 Yosys 0.71+59、nextpnr-ecp5 0.11.1-120、ecppack 1.4-88 和 Icarus Verilog 14.0 开发版。具体构建参数见 [FPGA 说明](docs/ecp5.md) 和 [S31 说明](docs/esp32-s31.md)。

在本机 macOS 工作区保留了已校验的 KiCad 安装镜像。若没有安装 KiCad，且该镜像尚未挂载，可在项目根目录临时只读挂载并复查。源工程压缩包不含镜像，解压到其他机器时使用已安装的 KiCad 或设置 `KICAD_CLI`。

```sh
mkdir -p .tools/mech/volume
hdiutil attach -nobrowse -readonly -mountpoint "$PWD/.tools/mech/volume" "$PWD/.tools/mech/KiCad.dmg"
python3 tools/check.py --cad
hdiutil detach "$PWD/.tools/mech/volume"
```

## 不能据此投板的原因

**电池。** J6 只保留一个两针 MX1.25，常规使用不接锂电池。纯电池带 5 V / 500 mA 主机负载时，3.3 V 电芯基准模型估算约需 1.77 A。[Molex 53398-0271](https://www.molex.com/en-us/products/part-detail/533980271) 每触点额定仅 1 A，已排除。须先通过[整板功耗和配套线束实测](power/J6.md)，再确定接口料号并定版。当前禁止接入真实电池或充电。

**启动和备用。** OTG 控制器要兼顾完全无电时独立接电脑冷启动、底板接入时 CC 和 VBUS 均关闭。候选控制器默认通告 1.5 A，需改变器件方案或取得符合默认 USB 电流的初始配置。CR1220 目标仍为一个月，两种模型估算约 18.92 和 47.17 mAh。必须测量备用电流、电压和掉电瞬态。

**接口与实测。** 高速 USB 回流、射频天线插头、按键帽、显示屏排线、储能件及接插件限高都需结合真实封装验证。SDRAM 自检会覆盖整个外部 SDRAM。程序和布线报告仅适用于各自的示例。
