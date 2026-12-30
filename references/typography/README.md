# 图中文字与代码排版

[个人规范](../../author-preferences.json) 中的 `results.displays.suggestion` 是一条可选建议。初次绘图时，可用同一张图、同一栏宽试排 Maple Mono 和论文原字体。若等宽字使方法名挤在一起，先让长图例和描述性文字沿用原字族。不要靠缩小整幅图来容纳长标签。

| 内容 | 试排方式 |
| --- | --- |
| 数字刻度、短图例、坐标标识、参数值 | 对齐小数点或位数时优先看等宽字。只在需要强调的标签上用 SemiBold |
| 实际代码、路径、命令 | 保留空格与运算符。需要读者逐字复制时关闭编程连字，试复制 `!=`、`<=`、`->` 和 `0O1Il` |
| 数学变量、下标、向量、数学伪代码 | 保留原有数学环境。代码里的 `x_i` 与数学中的 \(x_i\) 分开处理 |
| 中文、特殊符号及长句 | 逐字验证覆盖。缺字时为对应文本选用可覆盖的字体，避免无声替换 |

## 本地小样

[曲线](plot.py) 和 [代码片段](snippet.tex) 展示同一对解析函数，各宽 3.25 英寸。小样不代表实验结果。字体按文件加载，无需安装到系统。以下命令从技能目录开始，输出写入临时目录。Python 需已有 Matplotlib 和 NumPy。

```sh
typography="$PWD/references/typography"
out="$(mktemp -d)"
cd "$out"
export OPENTYPEFONTS="$typography/fonts:"
export TTFONTS="$typography/fonts:"
MPLBACKEND=Agg python3 -B "$typography/plot.py"
lualatex -no-shell-escape -halt-on-error -interaction=batchmode "$typography/snippet.tex"
pdflatex -no-shell-escape -halt-on-error -interaction=batchmode "$typography/sample.tex"
pdffonts sample.pdf
pdftotext -layout sample.pdf -
```

### Matplotlib

用 `FontProperties(fname=...)` 指定文件，只赋给目标对象。下面的 `fonts` 是本指南同级的 `fonts/` 目录。按实际项目字体设置数学字族。图内混排可将数学量单独放入 `$...$`。

```python
from matplotlib import rc_context
from matplotlib.font_manager import FontProperties

mono = FontProperties(fname=str(fonts / "MapleMono-Regular.ttf"), size=8)
with rc_context({"pdf.fonttype": 42, "text.usetex": False}):
    for label in [*ax.get_xticklabels(), *ax.get_yticklabels()]:
        label.set_fontproperties(mono)
    ax.legend(prop=mono)
    fig.savefig("plot.pdf")
```

`text.usetex` 需要在创建相应文本对象前确定。若项目使用 TeX 排字，在 TeX 端配置字体。本机 Matplotlib 3.9.4 直接用此版本 OTF 导出时，`pdffonts` 报告字体类型与嵌入文件不一致。上述 TTF 路线通过了嵌字检查。

### TeX 和 TikZ

LuaLaTeX 使用 OTF。XeLaTeX 使用同款 TTF，本机测试时这样能在 PDF 字体清单中保留可辨识的名称。[独立示例](snippet.tex) 展示了两种编译方式。只改局部标签时，可在已有 `fontspec` 的独立图件里定义新字族，再给单个节点应用。下例用于 XeLaTeX。

```tex
\newfontfamily\PlotMono{MapleMono-Regular.ttf}[
  BoldFont=MapleMono-SemiBold.ttf,RawFeature={-calt;-liga;-dlig}]
% Inside the tikzpicture
\node[font=\PlotMono\small] (batch) {batch = 32};
```

正文中的短代码可用 `{\PlotMono\detokenize{batch_size}}`，已有 `listings` 时可局部设置 `basicstyle=\PlotMono\small`。独立示例中的 `\setmonofont` 仅作用于示例文件。保持正文和会议模板的默认设置。TikZ 检查器会切换临时目录，执行前按上例设置绝对字体搜索路径。pdfLaTeX 稿件用 `\includegraphics` 引入独立编译的 PDF，匿名包只需实际引用的成图，无须携带字体目录。

### 验收

查看最终栏宽的成图和稿件页面。图例与相邻曲线、算符与上下标、负号与数字不能相撞。用 `pdffonts` 查实际字族以及 `emb` 列，检查是否出现未计划的替换或导出警告。用 `pdftotext -layout` 复查代码和刻度。检查 TeX 日志中的缺字，查看图中的方向箭头、零、字母 O、数字 1 和小写 l。若字体选择损害可读性，保留原稿样式。

字体来自 [Maple Mono v7.9](https://github.com/subframe7536/maple-font/releases/tag/v7.9) 的 `MapleMono-OTF.zip` 和 `MapleMono-TTF.zip`。仅附原版 Regular、SemiBold 和[原始许可证](fonts/LICENSE.txt)。复制或分发字体文件时保留许可证。
