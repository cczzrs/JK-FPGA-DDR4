# 选型与资料索引

[候选总表](candidates.csv) 聚合 [主要器件](core.csv)、[电源和开关](../power/parts.csv) 和 A0 已采用的上拉、去耦与下拉试值。每行提供用途、位号、数量、封装、依据及限制。表中保留被排除的料号供追溯。缺少精确料号、保护器件、连接器配线、完整无源器件和工艺物料，不能用于采购。

## 原始资料与使用方式

| 对象 | 资料 | 本次采用的内容及后续风险 |
| --- | --- | --- |
| U1 | [Lattice 框图与限制](https://www.latticesemi.com/api/document/download?id=50461)、[球位 CSV](https://www.latticesemi.com/api/document/download?id=50485)、[封装](https://www.latticesemi.com/api/document/download?id=213#page=121) | 从顶视图定位，A1 为空球位。381 球焊盘试值 0.40 mm，需跟板厂核扇出与阻焊。配置 JTAG 与片间 PARLIO 分开 |
| U2 | [乐鑫 1U 模组图 11-2](https://documentation.espressif.com/esp32-s31-wroom-1_wroom-1u_datasheet_en.pdf#page=68) | 14 + 12 + 14 + 3 个周边焊盘，20 个底部信号及 41 号地焊盘。热焊盘先分九块，接地过孔、盖油与钢网未定。核首版手册变化及具体料号交期 |
| U3、U4、X1 | [存储和时钟资料](../docs/ecp5.md) | 核对 x16 器件的 54 球分配、配置镜像 16 MiB 边界及 50 MHz 时钟输入 |
| U5 | [ADI MAX11125 第 16、19、34 页](https://www.analog.com/media/en/technical-documentation/data-sheets/max11120-max11128.pdf#page=16) | AIN0～7 对应 26、27、28、1～5 脚。每路只有一个驱动源，焊盘和金手指可在公共前端之前同网。要用公差核算 3.3 V 端点、过压和掉电输入，1 MS/s 是总转换率 |
| U7、U8、J4、J5 | [Codec](https://www.ti.com/lit/ds/symlink/tlv320aic3204.pdf)、[功放](https://www.ti.com/lit/ds/symlink/tpa2005d1.pdf)、[CTIA](https://source.android.com/docs/core/interaction/accessories/headset/plug-headset-spec) | 耳机 L、R、GND、MIC，喇叭独立差分输出。确认静音、偏置、功放限流、插入检测及底板模式失电隔离 |
| U9～11 | [SN74LVC1G32 DCK 第 3 与 49 页](https://www.ti.com/lit/ds/symlink/sn74lvc1g32.pdf#page=49) | 每色两路请求先做硬件 OR，经 U139 切换。需要核查复位默认态、LED 电流与引脚过压 |
| U130～148 | [TS3USB30E RSW 第 26 页](https://www.ti.com/lit/ds/symlink/ts3usb30e.pdf#page=26)、[TMUX1574 RSV 第 37 页](https://www.ti.com/lit/ds/symlink/tmux1574.pdf#page=37) | 自建焊盘按 UQFN 图，1 脚加长。选择脚与各自使能分离。默认关断的逻辑与电源状态见[电源说明](../power/README.md) |
| J7 与配合插座 | [机械依据、图纸与插拔条件](../docs/mechanical.md) | 只做专用核心板，正式板厂规则、5 V 适用性、卡扣及外形实配均未签核 |

带“候选”的元件尚未得到现货或交期承诺。下单前按完整后缀复核原厂生命周期、封装图修订、批次、可焊性与替代件。S31 模组、WSON Flash、三向开关、OLED 玻璃与电池线束优先复核。J6 载流不合格，U105 的默认通告不匹配，均不得直接下单装板。
