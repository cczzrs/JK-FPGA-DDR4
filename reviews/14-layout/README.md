# JK FPGA 14 · 正面对齐与焊盘分组

清单与逻辑同 [第 11 版](../11-layout/README.md)。正面按 2026-12-25 的手工摆放还原，两个 USB-C、8 颗白灯、拨码和 FPGA 都以板子中轴线 X = 34.80 mm 居中。拨轮、屏幕座与 U1030 共用 X = 16.30，三灯、三键、测试焊盘与 S31 共用 X = 54.65。测试焊盘按功能组重新编号，名称见 bom.csv。背面就近重排。**没有布线，没有做 ERC、DRC 或实测。**

- [JK-FPGA-layout.html](JK-FPGA-layout.html)：可移动布局，拖动后点右上角「保存 SVG」。
- [pair.png](pair.png)：双面图。[placement.csv](placement.csv)：坐标。
- 引脚表：[S31](s31-pins.csv)、[U1030](u1030-pins.csv)、[FPGA 新增](fpga-new-pins.csv)、[260 触点](edge.csv)。

导入调整后的 SVG：`adjust14.py 文件.svg`，随后运行 `final14.py`、`check14.py`、`draw14.py`、`generate14.py`。
