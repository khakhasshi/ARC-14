# 弧点 ARC-14 · 可动积木人仔

**设计与开发：JIANGJINGZHE 江景哲** · [@khakhasshi](https://github.com/khakhasshi)

**14 个关节，18 个角度参数。** 用 FreeCAD 调整姿势、修改零件，或从打印盘开始做一套实物。仓库还收录了两版注塑模具研究、八款手持道具和三色沙漠迷彩造型。

Open hardware articulated minifigure with editable FreeCAD models, print files, tooling studies and a Blender scene. Dimensions are in millimetres.

**[在线玩 3D 人仔 ↗](https://khakhasshi.github.io/ARC-14/)** · [下载 v0.1.0](https://github.com/khakhasshi/ARC-14/releases/tag/v0.1.0) · [中文使用说明](./使用说明.md) · [装配图 PDF](./ARC14_装配指南.pdf) · [开源许可](./LICENSE)

在浏览器里拖动旋转、点选身体部位调角度。点击左上角色名下的色块可以改色，点击「分享姿势」即可复制包含造型、关节角度、配色和视角的链接。[网页源码与构建方法](./web/README.md)

![ARC-14 素体挥手、迈步和坐姿](./ARC14.png)

## 第一次制作

| 想做什么 | 先试配 | 再打印 |
| --- | --- | --- |
| 自制头壳，整套 21 件，站高 40.20 mm | [接口试片](./STL/00_FitCard.stl) | [初版 3MF](./ARC14_Parts.3mf) · [分件 STL](./STL/) |
| 自备标准圆筒人仔头，打印 H1 的 20 件身体零件 | [六档颈柱](./MOLD_TW_H1/PRINT/00_NeckFit.stl) | [H1 版 3MF](./MOLD_TW_H1/PRINT/ARC14_H1_Parts.3mf) · [胸腔选型](./MOLD_TW_H1/README.md) |
| 已有初版身体，想换成自备头 | [六档颈柱](./MOLD_TW_H1/PRINT/00_NeckFit.stl) | 按试配结果只换 [Retro 胸腔](./MOLD_TW_H1/README.md)，保留原腰柱 |

按 **mm、100% 比例** 打印试片。H1 盘内默认是 500 档，若试配选了其他档位，请先替换 02 胸腔。各档对应颈柱的自由跨宽。头部配合、关节阻尼和耐久仍需实物验证。零件细小，有误吞风险。

## 打开模型

用 FreeCAD 打开 [原版素体](./ARC14.FCStd) 或 [H1 直装版](./MOLD_TW_H1/ARC14_H1.FCStd)，选择「01 动作控制 → 数据 → 姿势」。可选挥手、迈步、坐姿和装配分解等预设，也可自由调节。直接打开文件无需运行宏。其他 CAD 可导入 [原版 STEP](./ARC14.step) 或 [H1 STEP](./MOLD_TW_H1/STEP/ARC14_H1.step)。

### DCU 三色沙漠迷彩

[FreeCAD 双造型](./DCU/ARC14_DCU.FCStd) · [Blender 场景](./DCU/ARC14_DCU.blend) · [切换方法](./DCU/README.md)

![DCU 巡行和包扎休养两种造型](./DCU/ARC14_DCU.png)

选择坐姿会自动显示包扎和折凳。展示头、服饰与迷彩用于外观评估，未纳入模具。

### 微缩道具 · 八款

**[打开在线武器库](https://khakhasshi.github.io/ARC-14/#arsenal)** · [浏览全部模型和 STL](./Arsenal/README.md)

| [沙狐 SL-16](https://khakhasshi.github.io/ARC-14/#SL16) | [雨燕 PD-25](https://khakhasshi.github.io/ARC-14/#PD25) | [赤木 SG-32](https://khakhasshi.github.io/ARC-14/#SG32) |
| --- | --- | --- |
| ![沙狐](./docs/assets/SL16.webp) | ![雨燕](./docs/assets/PD25.webp) | ![赤木](./docs/assets/SG32.webp) |
| [雪隼 LR-39](https://khakhasshi.github.io/ARC-14/#LR39) | [岩犀 MG-36](https://khakhasshi.github.io/ARC-14/#MG36) | [极光 PX-29](https://khakhasshi.github.io/ARC-14/#PX29) |
| ![雪隼](./docs/assets/LR39.webp) | ![岩犀](./docs/assets/MG36.webp) | ![极光](./docs/assets/PX29.webp) |

| [BK-35](./BK35/) | [GC-35](./GC35/) |
| --- | --- |
| ![BK-35 单件和装配](./BK35/Preview.png) | ![GC-35 单件和装配](./GC35/Preview.png) |

所有道具均为实心微缩塑胶模型，握柱直径 3.18 mm。两款初版另含随手腕移动的装配模型。

在线试摆：[装备 BK-35](https://khakhasshi.github.io/ARC-14/#BK35) · [装备 GC-35](https://khakhasshi.github.io/ARC-14/#GC35)。在「武器库」切换道具或选择「空手」卸下。分享链接会保留道具和姿势。

### 注塑模具研究

两版都采用 A1515 共用模座与六组可换模仁。各目录包含可动总装、STEP、DXF、评审图册、BOM 工作簿与数字检查记录。

| 版本 | 制件 | 资料 |
| --- | --- | --- |
| P0 | 自制头壳，12 种共 21 件 | [设计假设](./MOLD_TW/README.md) · [12 页图册](./MOLD_TW/ARC14_TW_P0.pdf) |
| H1 | 自备头，11 种共 20 件；修改 M01 | [接口与变更](./MOLD_TW_H1/README.md) · [13 页图册](./MOLD_TW_H1/ARC14_TW_H1.pdf) |

<details>
<summary>查看模座和 H1 试配图</summary>

![P0 共用模座与六组排穴](./MOLD_TW/Preview.png)
![H1 颈柱和六档试配条](./MOLD_TW_H1/NeckFit.png)

</details>

**两版均处于开模评审阶段。** 下钢前还需验证球窝退芯、实际材料收缩和微量射出，完成模流、试模及加工图复核。

## 修改设计与反馈

- 在 FreeCAD 宏菜单运行 [ARC14.FCMacro](./design/ARC14.FCMacro) 可生成一份未保存的新素体。请保留同目录的 [尺寸与几何](./design/arc_parts.py) 和 [关节树](./design/arc_document.py)。开发环境为 FreeCAD 26.3、Blender 5.2.1。
- [导出脚本](./design/publish.py) · [模具重建说明](./design/mold/README.md) · [迷彩与场景脚本](./design/dcu/)。导出会写入成品目录，建议在单独的工作副本中运行。
- 欢迎通过 [Issues](https://github.com/khakhasshi/ARC-14/issues) 分享实物试配结果，请注明版本、设备、材料、打印方向、所选档位和松紧情况。

## 许可与署名

署名格式：**ARC-14 · JIANGJINGZHE 江景哲** · https://github.com/khakhasshi/ARC-14

允许商用。硬件与模具设计采用 [CERN-OHL-S-2.0](./LICENSES/CERN-OHL-S-2.0.txt)，脚本和宏采用 [GPL-3.0-only](./LICENSES/GPL-3.0-only.txt)，原创图文及 Blender 展示场景采用 [CC BY-SA 4.0](./LICENSES/CC-BY-SA-4.0.txt)。对外分发产品时须向接收者提供相应完整设计源文件或告知获取地址。发布改版须遵守对应的共享条款，详见 [许可范围](./LICENSE)。

本项目独立设计，与 LEGO 集团无隶属或授权关系。LEGO 为其权利人的商标，仅用于描述接口兼容目标。第三方资料及商标仍归各自权利人所有。
