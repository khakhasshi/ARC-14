# ARC-14 人仔工坊

设计与开发：**JIANGJINGZHE 江景哲** · [在线打开](https://khakhasshi.github.io/ARC-14/)

使用支持 WebGL 2 和 `DecompressionStream` 的现代浏览器。拖动人仔旋转，用滚轮或双指缩放，按住 Shift 拖动或用双指平移。点击人仔部位打开对应的角度面板。键盘聚焦画布时可用方向键、加减号和 Home。左上三个色块可改色。

打开[武器库](https://khakhasshi.github.io/ARC-14/#arsenal)，点击任意缩略图即可试戴，也可以随机抽取一款。点「完成搭配」返回动作面板，用左右箭头快速切换八款道具或空手。道具随右腕移动，点击道具即可调节右臂。预设动作会调整右臂以适应握持。切换造型保留道具，并恢复该造型的初始姿势和颜色。重置可卸下道具。

分享链接将造型、道具、角度、颜色和视角写入 URL 的 `#` 片段，无需登录。保存图片导出透明背景 PNG。自由调节提供运动学预览，未模拟零件碰撞、材料弹性或重力。

## 运行与发布

[`docs/`](../docs/) 内是完整静态站点，GitHub Pages 从 `main` 的 `/docs` 目录发布。主页面样式和结构可直接修改；脚本使用 Node.js 22 构建。以下命令从仓库根目录运行：

```sh
python3 -m http.server 8652 --directory docs --bind 127.0.0.1
```

打开 [本地站点](http://127.0.0.1:8652/)。修改 `main.js` 或 `viewer.js` 后，在另一终端执行：

```sh
npm ci --prefix web
npm run build --prefix web
```

运行 `python3 web/check.py` 测试桌面和手机布局、造型切换、预设、关节、配色、分享与 PNG 下载。依赖 Python Playwright 和 Chromium，可用 `python3 -m pip install playwright pillow`、`python3 -m playwright install chromium` 安装。也可在脚本后传入线上地址。

## 从 FreeCAD 重新导出

仅修改界面时无需导出模型。`export.py` 读取 `ARC14.FCStd` 和 `DCU/ARC14_DCU.FCStd` 的关节树、各零件局部网格和分面颜色。道具目录由 [gear.json](../design/gear.json) 定义，几何来自 BK、GC 装配文档及 [Arsenal](../Arsenal/) 中的单件模型。`pack.py` 用 Blender 计算平滑法线，按硬边和颜色拆分顶点，生成三个 gzip 压缩的二进制包。坐标单位为毫米，Z 轴朝上。缩略图使用与网页相同的 Three.js 渲染器生成。

以下为 macOS 示例（FreeCAD 26.3、Blender 5.2.1），需要本地站点保持运行：

```sh
FC=/Applications/FreeCAD.app/Contents/Resources
env PYTHONPATH="$FC/lib" QT_PLUGIN_PATH="$FC/lib/qt6/plugins" QT_QPA_PLATFORM=offscreen "$FC/bin/python" web/export.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python web/pack.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python web/check_fit.py
python3 web/thumbnails.py
```

提交更新后的 `docs/` 及对应源文件。许可范围见 [LICENSE](../LICENSE)，第三方组件声明见 [Three.js](../docs/assets/three-LICENSE.txt) 与 [Lucide](../docs/assets/lucide-LICENSE.txt)。
