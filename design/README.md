# JK FPGA 第 14 版定稿与交接记录

2026-12-25 用户确认正面布局定稿。需求以 [docs/requirements.md](../docs/requirements.md) 为准，本页记录设计结果、原因和待办。**当前只有清单、引脚、逻辑和摆放，没有原理图和布线，没有做 ERC、DRC 或实测，禁止投板。**

![双面布局](pair.png)

## 文件

| 文件 | 内容 |
| --- | --- |
| [JK-FPGA-layout.html](JK-FPGA-layout.html) | 可移动布局，浏览器直接打开 |
| [bom.csv](bom.csv)、[placement.csv](placement.csv) | 456 项清单、452 件坐标。原点为正面左下角，单位 mm |
| [s31-pins.csv](s31-pins.csv)、[fpga-pins.csv](fpga-pins.csv)、[u1030-pins.csv](u1030-pins.csv) | S31、FPGA 381 球、U1030 的 60 个信号 |
| [edge.csv](edge.csv)、[switch-pins.csv](switch-pins.csv) | 260 触点、8 颗信号开关逐脚网络 |
| [status-regs.csv](status-regs.csv) | S31 经 I²C 读 U1030 的状态位 |
| [cpld/](cpld/) | U1030 逻辑 ctrl.v、顶层 top.v、仿真 tb.v、引脚约束 ctrl.lpf |

元件数：芯片 36，电阻 185，电容 152，封装位 428（正面 23，背面 405）。

## 芯片

| 功能 | 位号 |
| --- | --- |
| 核心 | U1 LFE5U-25F，U2 ESP32-S31-WROOM-1U，U3 32 MB SDRAM，U4 32 MB Flash，X1 50 MHz |
| 输入限流、选择、充电 | U1001 金手指、U1002 调试口、U1062 电池（TPS259470A）；U101、U102（TPS2121）；U1061 BQ21040 |
| 电源转换 | U1000 常供 3.3 V，U112 S31 3.3 V，U111 FPGA 3.3 V，U113 1.1 V，U114 2.5 V，U109 5 V 外设 |
| 输出与外设电源 | U108、U107 OTG 5 V，U121 TF，U3060 屏幕 4.0 V（LP5907SNX-4.0） |
| 管理与监测 | U1030 LCMXO2-640HC-4MG132C，U1040 PWR 键硬件与门，U1063 INA3221，U117、U1020～U1022 电压监测，U105 OTG 口 Type-C 识别 |
| 信号开关 | U130 OTG 高速，U149 调试 USB，U133 OLED I²C，U135 串口与复位，U136 JTAG，U140～U142 PARLIO 断电隔离 |

## U1030 的作用

开关机与 FPGA 上下电顺序、关机放电、底板识别、信号开关使能、OTG 输出互锁、通知底板“核心板供电有效”、OLED 供电与复位顺序、拨轮和 OTG 状态选路、状态汇总与中断、唤醒 S31。不负责过流保护、电源选择、充电、测量和高速数据。

- **空白时**：外部电阻保证 S31 开机，U130、U149 接通本机口，其余开关断开，FPGA 不供电。OE# 和 START_OK 的外部电阻为 4.7 kΩ，因为配置期内部弱下拉最大 305 µA，47 kΩ 压不住。
- **烧录**：S31 经电源 I²C 写入。空白器件的 I²C 烧录口默认开启。
- **两个端口**：手册规定主 I²C 不能同时用于烧录和用户数据，所以状态读取另用普通引脚上的从机。

| I²C 地址 | 对象 |
| --- | --- |
| 0x40 | U1030 烧录口，时钟经拨码第 1 位 |
| 0x41 | U1063，A0 接 VS |
| 0x42 | U1030 状态，只读，读地址 0 清中断 |

## 用户已定的决定

| 项目 | 决定 |
| --- | --- |
| 供电 | OTG 口不受电。来源为金手指、调试口、锂电池。电池座 JST PH 2.0 两针。功率与工作方式由 S31 软件管理 |
| PWR 灯 | 由 VSYS 供电，受 PWR 键控制 |
| 模拟输入 | 只留 AIN0、AIN1，用 ADC1，无运放 |
| 白灯 | 1～2 归 U1030，3～4 归 S31，5～8 归 FPGA，由引脚直接点亮，8 个触点与灯脚直连 |
| DONE 灯 | 由 FPGA DONE 脚直接点亮，R2002 为 1 kΩ |
| 拨码 | 1 烧录口开关，2 开机方式，3 S31 分区，4 S31 用户，5～8 FPGA 用户 |
| 扩展口 | 取消 TCA9535，5 个控制信号由 S31 的 ADC1 引脚直连，状态经 U1030 读取 |
| U1063 | 保留 |
| 电容 | 只做第一步精简。共用去耦和减少 VSYS 储能未采用 |
| 引脚 | S31 的 GPIO 池随布线分配。AIN2～AIN7 的 6 个触点留空 |
| 布局 | 正面对齐见需求文档，小件和其余芯片全部背装 |

## 对软件和底板的要求

- S31 深睡前锁定 FPGA_REQ、HOST_REQ、V5_REQ、CLK_STOP、CHG_STOP，否则恢复默认值。CLK_STOP 只能拉低或放开。
- S31 关闭 TF 电源前先放开 TF 引脚。更新 U1030 时 FPGA 会断电重启。
- 核心板供电有效信号（触点 116）无效时，底板停止驱动 119 路 FPGA 触点、5 路扩展 GPIO 和 AIN。
- 8 个灯触点底板只接收，底板无电时不得吸电流。

## 已验证

- U1030 逻辑仿真全部通过，故意改错能被测出。综合约 310 个查找表，60 个引脚，同封装 1200HC 布线通过。
- 独立脚本核对了元件齐全、间距、边界、卡扣区、背面 2 mm 限高、USB 壳脚、引脚唯一性、灯触点与灯脚对应和正面对齐。
- 编辑器在 Chrome 中实测了拖动、旋转、换面、撤销、保存和导入。

## 待办

1. **12 颗待定阻值**：R1016、R1021、R1025、R1031、R1033、R1037、R1123、R1411～R1415。OVLO 断开点须低于 5.5 V，U1062 限流约 1.8 A。
2. **U1030 正式工程**：在 Lattice Diamond 加入 EFB 主 I²C，I2C_PORT 设为 ENABLE，接 C8、B8，并对 640HC 复核时序。不要占用 SN、PROGRAMN。
3. **待核元件**：清单中标“待核”的项，包括屏幕电荷泵电容和 IREF、U105 冷启动、X1 的 OE 极性。省掉的 C3042、C3043 要按屏厂电路图确认。
4. **SW5 拨轮型号未定**，现用参考尺寸。
5. **封装待核**：U1030 焊盘图、U3060、D2000、D2001。
6. **布线重点**：限流芯片到测流电阻的直线距离：调试口 U1002～R1402 为 18.2 mm，金手指 U1001～R1401 为 8.3 mm，铜皮要加宽，布线前可先把 R1402 挪近。AIN 焊盘离触点约 30 mm，注意干扰。OTG 走差分。
7. **下一步**：定电路参数，画 KiCad 原理图，再布线。

## 继续修改布局

生成脚本在本机 `reviews/14-layout/`，该目录被 git 忽略，并依赖 `reviews/` 下的旧版数据。求解器在 `.tools/mech/solver`，用 `/usr/bin/python3` 运行。

```sh
cd reviews/14-layout
export PYTHONPATH=../../.tools/mech/solver
/usr/bin/python3 -B adjust14.py 用户保存的.svg   # 拖动过的元件不动，其余重排
/usr/bin/python3 -B final14.py                    # 重分引脚
/usr/bin/python3 -B check14.py
/usr/bin/python3 -B draw14.py && /usr/bin/python3 -B generate14.py
NODE_PATH=../../.tools/mech/browser/node_modules node verify.cjs
```

逻辑仿真：`iverilog -g2012 -s tb -o tb ctrl.v tb.v && vvp tb`，工具在 `~/oss-cad-suite/bin`。改完 `docs/requirements.md` 后运行 `python3 design/tools/md2html.py` 同步网页版。

## 主要资料

[MachXO2 手册](https://www.latticesemi.com/view_document?document_id=38834)、[MachXO2 烧录指南](https://www.latticesemi.com/view_document?document_id=39085)、[ECP5 硬件清单](https://www.latticesemi.com/view_document?document_id=50482)、[TPS25947](https://www.ti.com/lit/ds/symlink/tps25947.pdf)、[TPS2121](https://www.ti.com/lit/ds/symlink/tps2121.pdf)、[TPS63802](https://www.ti.com/lit/ds/symlink/tps63802.pdf)、[LP5907](https://www.ti.com/lit/gpn/lp5907)、[OLED 手册](https://www.buydisplay.com/download/manual/ER-OLED0.49A1-1_Datasheet.pdf)、[白灯手册](https://www.kingbrightusa.com/images/catalog/SPEC/APHHS1005QWF-D.pdf)
