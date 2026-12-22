# 台灣模具 P0 · 本機重建

H1 直裝版：先設定 `export ARC_EDITION=H1`，並用新的 `ARC_WORK`。預設仍為 P0，兩版輸出目錄分別是 `MOLD_TW_H1/` 與 `MOLD_TW/`。H1 產出 DFM、M01 和其他模具後，依序執行 `runfc head_check.py print` 和 `runfc head_check.py`。圖冊前另渲染 `neck 1500 36` 與 `coupon 1700 32`，產物名稱改用 `ARC14_TW_H1.pdf`。接口尺寸集中在 `edition.py`，外形由 `direct_head.py` 產生。

從工作區根目錄執行。`products.py` 定義原始人仔件號、射出件修訂、材料假設、各穴局部基準及入子；`tool.py` 定義 A1515 板組、澆口、排氣、水路、頂出。產出目錄是 `MOLD_TW/`。重跑前將現有成品移至版本目錄，或在工作區副本內操作。`ARC_WORK` 指向本次的獨立暫存目錄。

```zsh
export ARC_WORK="$PWD/.tw_build"
FC=/Applications/FreeCAD.app/Contents/Resources
function runfc() {
    local job=$1
    shift
    env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$FC/lib" QT_PLUGIN_PATH="$FC/lib/qt6/plugins" QT_QPA_PLATFORM=offscreen "$FC/bin/python" -u "design/mold/$job" "$@"
}
runfc model.py
runfc freecad_release.py MASTER DFM M01 M02 M03 M04 M05 M06
runfc inspect_tool.py BASE M01 M02 M03 M04 M05 M06 DFM SLIPS
uv run --no-project --isolated --with xlsxwriter python design/mold/tables.py
uv run --no-project --isolated --with ezdxf python design/mold/layout.py
```

`render.py` 使用上一步的三角網格在 Blender 背景進程渲染。以下任務各執行一次：`open 1300 32`、`array 2200 30`、`explode 900 26`、`dfm 620 26`、`rear 660 23`、`cores 1170 32`。

```zsh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python design/mold/render.py -- open 1300 32
uv run --no-project --isolated --with reportlab python design/mold/dossier.py
pdftoppm -singlefile -png -scale-to 2160 MOLD_TW/ARC14_TW_P0.pdf MOLD_TW/Preview
runfc archive_checks.py
```

設計修訂要同時更新 `project.py`、`dossier.py` 的製程備註與文件中固定數字。變更料件、收縮率、分模方向、行程或機台規格後，必須重做幾何、干涉及試算檢查。幾何檢核不替代模流及試模。
