# ECP5 选型、球位与最小工程

[球位表](../fpga/pins.csv)包含 381 个实际焊球，已按 Lattice ECP5U-25 引脚表核查。当前分配用于原理图和布线试验。封装侧视图、空焊位、走线时序、电源裕量及装配检查仍须在完整设计中复核。

## 器件与机械边界

| 位号 | 候选订货号 | 已核实的参数与依据 |
| --- | --- | --- |
| U1 | LFE5U-25F-6BG381C | 商业级、速度级 6、[无铅 caBGA381](https://www.latticesemi.com/api/document/download?id=50461#page=100)。[封装图 §116](https://www.latticesemi.com/api/document/download?id=213#page=121)给出 17.00 ± 0.10 mm 见方，球距 0.8 mm，高度 1.40 ± 0.10 mm |
| U3 | IS42S16160J-6BLI | [3.3 V SDR SDRAM，16M × 16，4 个内部 Bank，256 Mbit](https://www.issi.com/WW/pdf/42-45S83200J-16160J.pdf#page=1)，32 MiB。按 [x16 引脚图](https://www.issi.com/WW/pdf/42-45S83200J-16160J.pdf#page=6)用 8 × 8 mm、0.8 mm 球距的 54 球 TF-BGA。[订货表](https://www.issi.com/WW/pdf/42-45S83200J-16160J.pdf#page=60)列出工业级无铅版本 |
| U4 | W25Q256JVEIQ | [Winbond 选型表第 28 页](https://winbond.com/export/sites/winbond/product-selection-guide/file/2025-Product-Selection-Guide-Winbond-Code-Storage-Flash-Memory.pdf#page=28)列出 WSON-8，8 × 6 mm，2.7～3.6 V，256 Mbit，支持 Quad SPI。注意核对封装方向和地址模式 |
| X1 | ECS-3225MV-500-CN-TR | [50 MHz CMOS 有源振荡器](https://ecsxtal.com/products/oscillators/surface-mount-oscillators/ecs-3225mv-500-cn-tr/)，3.2 × 2.5 mm，1.62～3.63 V，±25 ppm，按 3.3 V 设计 |

U1 的定位角在左上方。按顶视图，A 行在上，列号向右增加。20 × 20 个理论格点中 19 处无焊球，包含 A1。核对 [Lattice BGA 布线示例](https://media.latticesemi.com/view_document?document_id=671#page=24)时还需按实际板厚及板厂孔径重新评估扇出。U3 靠右上角的数据总线，U4 的六条配置线从 U1 左下角引出。若 U4 放在 U1 右下方，需特别复核穿越 FPGA 下沿的长度及参考平面。U1 的 6 个 RESERVED 球 W4、W5、W8、W9、W10、W11 以及 26 个 NC 球均不接网络。

上述为技术选型依据。当前库存、生产状态变更、完整订货后缀及批次可用性需要下单前向原厂或授权渠道核对。U3 和 U4 各有 32 MiB，即各 33,554,432 字节。

## 原理图连接与扩展余量

[引脚源表](https://www.latticesemi.com/api/document/download?id=50485)为修订版 2.0。执行 `python3 fpga/pins.py --refresh` 可下载到忽略目录并校验文件摘要。执行 `python3 fpga/pins.py` 可离线比对工程分配，检测到 OSS CAD Suite 时还会读取 LFE5U-25F 的 iodb.json。本机 197 个可编程引脚的焊球、PIO 站位、Bank 和第二功能均与 Trellis 一致。若上游换版，应先复核差异再更新摘要。更改网络分配请修改 [pins.py](../fpga/pins.py) 中的分配规则，在核对原厂表后运行 `python3 fpga/pins.py --refresh --write`。

| 用途 | 用户 I/O 数 | 球位或说明 |
| --- | ---: | --- |
| 50 MHz | 1 | A10，PT27A，PCLKT0_1，Bank 0 |
| SDRAM | 39 | DQ[15:0] 在 Bank 1，A[12:0]、BA[1:0]、DQM[1:0]、CKE、CLK、CS#、WE#、CAS# 和 RAS# 在 Bank 2、3 |
| S31 PARLIO | 10 | D0～D7 依次为 A3、B3、B5、C5、C3、D3、E5、F5，CLK 为 F2（PCLKT7_0），VALID 为 E2，均在 Bank 7 |
| 按键、拨轮和指示灯 | 9 | HMI_KEY 与 HMI_JOG 为 6 路输入，FPGA_LED 为 3 路高有效请求，用于后级硬件 OR |
| MAX11125 | 6 | SCLK、CS#、DIN、CNVST# 接 U18、U17、U19、T18。DOUT、EOC# 由 T19、R18 接收。[ADC 引脚说明](https://www.analog.com/media/en/technical-documentation/data-sheets/max11120-max11128.pdf#page=16) |
| 配置 Flash | 5 | R2（CSSPIN）和 IO0～IO3（W2、V2、Y2、W1）。专用 U3 球（CCLK）另计 |
| Bank 8 预留 | 8 | R1、R3、T1、T2、T3、U1、U2、V1 暂不外引，防止后续配置模式变化影响扩展 |
| 金手指普通扩展 | 119 | 59 个配对位置与 1 个单端位置。10 对可直接评估为外部 PCLK 输入。详见[金手指表](../hardware/edge.csv) |
| **合计** | **197** | [器件封装汇总](https://www.latticesemi.com/api/document/download?id=50461#page=98) |

CSV 中 `priority` 按 1 时钟及配对、2 其余高速对、3 其余成对位置、4 单端排序。`True_OF` 为正端，`Comp_OF` 为反端。配对仅描述原厂引脚的物理关系，当前对外按 3.3 V 通用单端 I/O 计。使用差分标准前还要核对具体 Bank 的驱动能力、VCCIO、VREF、终端及走线。底板在 FPGA 断电、配置或复位期间应保持高阻，不得将 5 V 接入 GPIO。

### 配置与供电

- 20 个 VCC 球接 1.1 V，4 个 VCCAUX 球接 2.5 V，18 个 VCCIO 球暂按 3.3 V，99 个 GND 接地。Bank 0、1、2、3、6、7、8 均已列出。原厂 CSV 给 JTAG 单独标记 40，实际由 VCCIO8 供电。[电源说明](https://www.latticesemi.com/api/document/download?id=50461#page=93)和 [JTAG 说明](https://www.latticesemi.com/api/document/download?id=50461#page=48)
- CFG[2:0] 对应 R4、T4、U4，选 010 进入 Master SPI。Flash CLK 接 U3 球。按 [sysCONFIG 表 6.1](https://www.latticesemi.com/api/document/download?id=50462#page=26)对 R2 的 CSSPIN 用 4.7 kΩ 上拉、四根数据线用 10 kΩ 上拉至配置 I/O 电源。避免将 T2 的 CSN/SN 误作 Flash 片选。PROGRAMN、INITN、DONE 分别在 W3、V3、Y3，预留测试点。满足 [VCCIO8 及 Flash 上电顺序](https://www.latticesemi.com/api/document/download?id=50461#page=52)，在配置电源过晚建立时按手册保持初始化状态。
- TCK、TMS、TDI、TDO 分别在 T5、U5、R5、V4。用硬件互斥切换到 S31 或金手指，避免两路调试主机并驱。JTAG 间接写 Flash 还需核对用户位流中 [Master SPI 端口设置](https://www.latticesemi.com/api/document/download?id=52228#page=5)。调试阶段先验证低地址启动、回读和断电加载，再检验 16 MiB 分界两侧的访问及复位后地址模式。当前 ecppack 目标未显式启用四线启动或验证上半区读写。

## 最小工程与验证

从仓库根目录执行。依赖 Python 3、make、Icarus Verilog、Yosys、nextpnr-ecp5 与 Project Trellis。

```sh
make -C fpga check
python3 fpga/pins.py --refresh
```

第一条在 `fpga/build/` 下生成 LPF、综合日志、布局布线报告、配置文本和实验位流。第二条只在需要重新对照原厂 CSV 时联网执行。未自动检测到器件数据库时可加 `--trellis /path/to/LFE5U-25F/iodb.json`。只仿真用 `make -C fpga sim`。

本机检查使用 Yosys 0.71+59（d9358f38c）、nextpnr-ecp5 0.11.1-120-ge6788bb7、ecppack 1.4-88-g2d12005、Icarus 14.0 开发版。固定参数 `--25k --package CABGA381 --speed 6 --seed 1 --freq 50`，程序核查布局布线报告中目标为 LFE5U-25F-6CABGA381，外部时钟进入全局时钟网络。

| 目标 | 实际检查结果 | 证据边界 |
| --- | --- | --- |
| heartbeat | 4 个 I/O，路由后内部 Fmax 估计 221.48 MHz，生成 582,369 字节位流。仿真用缩短分频检查 45 个上升沿 | [RTL](../fpga/rtl/heartbeat.v)按 50 MHz 每 0.5 秒轮换红、绿、蓝请求。样板验证时应让 S31 撤销 LED 请求 |
| fit | 184 个非配置用户 I/O 一次占位，估计 100.81 MHz，通过 50 MHz 约束 | 仅将 182 路输入送入寄存器和异或逻辑，占用时钟和一个输出。故意不生成位流。此测试不验证实际 SDRAM 或 ADC 时序 |
| parlio | 11 个 I/O，路由后内部 Fmax 估计 146.31 MHz，生成 582,369 字节位流 | 当前 1 MHz 接口实验。Yosys 发出三态支持有限的告警，[检查脚本](../fpga/check_fit.py)已核验 10 个共享使能的三态驱动器及布线后 10 个带 I/O/T 连接的 BIDIR 单元 |
| sdram | 43 个 I/O，路由后内部 Fmax 估计 147.84 MHz，生成 582,369 字节位流 | U3 对应的 16 个 DQ 均通过三态使能与布局布线后的双向检查。外部 SDRAM 时钟为 25 MHz |
| adc | 15 个 I/O，路由后内部 Fmax 估计 223.21 MHz，生成 582,369 字节位流 | SPI 模式 3 的外部时钟读数实验，结合 6 路按键与 3 路 LED |

Fmax 仅为这些小设计的片内寄存器路径估算。外部器件建立时间、保持时间、时钟偏斜、输入输出延迟及板上波形尚待验证。实验镜像尚未实际下载。使用前须确认未使用的 SDRAM、Flash、ADC 和其他外设控制端有安全静态电平。

## 10 线 PARLIO 实验协议

[回显状态机](../fpga/rtl/parlio_echo.v)和[实际管脚封装](../fpga/rtl/parlio_demo.v)只用于低速、每次一帧的半双工实验。两侧均关闭输出时 10 根线由外部弱下拉置低，需实测上拉、泄漏、电容及释放后电平。两端必须能同时撤销数据、CLK、VALID 的输出使能。

1. 复位后保持空闲至少 10 µs。S31 发起一帧，CLK 约 1 MHz，在下降沿准备数据，上升沿于 VALID 高时采一个字节。支持 1～32 字节，先测 4、8、16、32 字节。VALID 可在最后一个数据上升沿后的下降沿撤销。
2. S31 随即释放所有线并转为接收。FPGA 从识别到 VALID 下降沿开始等待 1 ms，最后 5 µs 内检测到任何线为高即取消回送。等待中出现下一帧也取消待回送数据。
3. FPGA 先输出 4 个 VALID 低的时钟，再以同一字节顺序输出载荷。末尾补 4 个 VALID 低的时钟，低半周期后整体高阻。S31 应比对回读长度和内容，收到后留出至少 10 µs 空闲。S31 超时建议先设 5 ms。
4. 接收时 VALID 为高且 100 µs 无时钟上升沿、超过 32 字节或 FPGA 复位都会丢弃未完成交易。重新观察到空闲后才允许下一帧。S31 中途掉电引起的 VALID 下降可能等价于短帧，当前只能在 S31 端核对长度。后续应用协议需定义完整性、序号及重试机制。

[测试台](../fpga/tb/parlio_tb.v)已仿真四种帧长、失钟、过长帧、换向期间新请求、释放后数据线仍高、发送途中复位、后续正常回显及断开弱下拉后十线高阻。持续低电平不证明另一端已经高阻，测试台也无法证明 S31 退出 DMA 后的真实 GPIO 行为。首次联调应先单测 S31 发送后十线高阻，再接入回显镜像，并同时观察时钟、VALID 与数据线。该例使用 50 MHz 过采样，不能据此推断高速跨时钟域收发能力。

## SDRAM 独立自检

**此位流会覆盖 SDRAM 中的全部数据。** 只用于专门的存储器测试，不能在需要保留用户数据时加载。先确认 S31 对 LED 的点亮请求全部为低。红灯锁存比较错误，蓝灯标示读回阶段，绿灯表示已完成两个写读循环且尚未发现错误。再次写入前会继续自动刷新，整套测试循环运行。

[U3 焊球表](../fpga/sdram_pins.csv)采用 ISSI 数据手册第 6 页 x16 版本的顶视图和封装中心坐标，右为 +X，下为 +Y。列 4、5、6 无球，E2 悬空，E8 接 DQM0，F1 接 DQM1。生成脚本核对 39 根接口信号与 U1 一一对应。执行 `python3 fpga/sdram_pins.py` 验证，显式加 `--write` 才会重建球位表。

[自检 RTL](../fpga/rtl/sdram_bist.v)用 50 MHz PCLK 的寄存器输出 25 MHz 时钟，下降沿更新指令，先发 200 µs 空操作、预充全部 Bank、两次刷新和 CL2/BL1 模式字。四个 Bank 轮流访问，字地址从高到低依次分为 13 位行号、9 位列号和 2 位 Bank。先写读地址低 16 位，再写读地址高 16 位的反码。每 16 个字发一次刷新。依据 [ISSI 初始化要求](https://www.issi.com/WW/pdf/42-45S83200J-16160J.pdf#page=21)及[时序表](https://www.issi.com/WW/pdf/42-45S83200J-16160J.pdf#page=18)复核。

[独立端口模型](../fpga/tb/sdram_tb.v)在 4 个 Bank、每个 2 行、每行 512 个字的缩小范围运行。两种数据模式合计 8192 写和 8192 读，含 5.4 ns 读输出延迟。正常测试和地址 42 翻转一位的故障注入均通过。含初始化的最大刷新间隔为 156 个 SDRAM 周期，运行中为 148 周期。模型只覆盖所用指令与部分时序，未覆盖全容量、板级负载、掉电保持或电源切换。必须在样板上验证 DQ 采样窗口和时钟相位，且持续切换电源时需另外观察 FPGA 启动计数与 SDRAM 校验结果。

## MAX11125 与共享按键显示

[独立 ADC 示例](../fpga/rtl/adc_demo.v)假定 ADC 已上电稳定且保持单端默认配置。按 [MAX11125 串行时序](https://www.analog.com/media/en/technical-documentation/data-sheets/max11120-max11128.pdf#page=18)及[手动模式寄存器](https://www.analog.com/media/en/technical-documentation/data-sheets/max11120-max11128.pdf#page=25)发送 `0x0804 | (通道号 << 7)`，循环请求 0～7。SCLK 空闲高，下降沿更新、上升沿采样。外部时钟下 CNVST# 固定高，无需 EOC#。丢弃前三帧，后续由 DOUT 高四位识别返回通道。50 MHz 基准下 SCLK 为 6.25 MHz，帧间隔 144 个基准周期，理论总速率约 347.2 kS/s，每路约 43.4 kS/s。

同时按住的按键按红 1、绿 2、蓝 4 相加选择显示通道，松开全部则显示通道 0。采样值位 9、10、11 分别显示到红、绿、蓝 LED。拨轮左、右、下压分别强制本侧红、绿、蓝请求有效。输入低有效，示例未消抖。检查 FPGA 输出时应撤销 S31 侧的 LED 请求。

[测试台](../fpga/tb/adc_tb.v)使用前一请求编号产生模拟返回字，包含 15 ns 的 DOUT 延迟。已核对 106 帧的命令字、帧间隔、返回数据、按键选路与拨轮。该模型只检查数字接口，尚未测量模拟量程、精度、实际流水延迟或最高采样率。此例与 PARLIO 回显分别构建，持续向 S31 上传采样流还需要缓冲及带宽验证。
