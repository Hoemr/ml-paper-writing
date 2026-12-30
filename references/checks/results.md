# 结果与图件溯源

把[稿件记录](project.md)中同一篇论文的协议、指标、数字位置和图源连起来。只有局部文字润色，且未影响数字、协议或图件时，无需为整稿建档。下面的数值和字段均为演示。

```sh
python3 scripts/verify_paper.py /path/main.tex --only evidence.results,evidence.figure_sources --out /tmp/paper-evidence
```

## 一份记录，多处引用

将下列字段合并入 `verification/paper.json`。`sources` 路径相对该文件解析。CSV 应保存逐单位结果，保留原始精度和表头。样例的 `trials.csv` 如下。

```csv
arm,seed,batch,split,mse
A,1,32,test,1
A,2,32,test,3
```

```json
{
  "sources": {
    "runs": "trials.csv",
    "draw": "render.py",
    "sample": "layout.json"
  },
  "protocols": {
    "test32": {
      "name": "Held-out test, batch 32",
      "source": "runs",
      "where": {"split": "test", "batch": 32},
      "units": [1, 2]
    }
  },
  "metrics": {
    "mse": {"name": "MSE", "column": "mse", "direction": "min"}
  },
  "displays": {
    "tab:test": {"role": "comparison", "ours": true, "metrics": ["mse"], "protocol": "test32"}
  },
  "results": {
    "testA": {
      "protocol": "test32", "metric": "mse", "where": {"arm": "A"},
      "unit": "seed", "n": 2, "stat": "mean", "digits": 2,
      "uses": [
        {"label": "tab:test", "row": "Method A", "column": 2},
        {"anchor": "The test error is "}
      ]
    },
    "testA_sd": {
      "protocol": "test32", "metric": "mse", "where": {"arm": "A"},
      "unit": "seed", "n": 2, "stat": "sd", "digits": 2,
      "uses": [{"label": "tab:test", "row": "Method A", "column": 2, "part": "error"}]
    }
  },
  "figure_sources": {
    "fig:groups": {
      "kind": "mixed", "source": "draw", "asset": "figures/groups.pdf",
      "panels": {
        "a": {"kind": "illustration"},
        "b": {
          "kind": "model", "source": "sample",
          "expect": {"sample_id": 21, "split": "test"},
          "indices": {"field": "groups", "macro": "vx", "repeat": 2}
        }
      }
    }
  }
}
```

在 `tab:test` 中，`Method A (ours) & $\mathbf{2.00}\pm1.41$ \\` 与正文 `The test error is 2.00.` 共用同一组种子。`row` 按第一列的唯一文字片段定位，列号从 1 起且包含方法列。使用 `anchor` 时，原文片段须全稿唯一，后面紧接普通数字。主值和误差分别登记。摘要、正文、表格、附录中同一数字的所有位置写入同一个 `uses`，同一位置不得绑定两个结果。

- `results.where` 先按 CSV 字符串精确选行。`protocols.where` 和 `metrics.where` 再核对每一个入选行。多协议共用文件时在选行条件里明确限定协议。`unit` 可以填单列名或列名列表，如 `["subject","night"]`。统计单位须唯一，数量必须等于 `n`。单列单位可用 `protocols.units` 锁定具体编号。
- 协议的 `source` 指向数据，指标的 `column` 指向数值列。可在结果上重申 `source`、`column`，或在某次引用重申 `protocol`、`metric`。若重申，必须相符。共用同一协议的整表可额外登记 `displays.<label>.protocol`。普通表头能唯一对应已登记指标时，检查列名；复杂表头要逐项复核。
- `stat` 支持 `mean`、样本标准差 `sd` 和标准误 `se`。`digits` 为展示的小数位，十进制舍入，恰好居中取偶。显式 `\%` 将原始比例乘 100 再舍入。误差项用 `part: "error"` 定位 `\pm` 或 `±` 后的数字。合并表格、置信区间、复杂宏和非标准汇总，可先从可审计脚本导出单独的汇总列，登记该列并复核计算依据。
- 相对指标在 `metrics` 中给出 `denominator` 列名和 `normalize`。`before` 先逐单位相除再统计，`after` 对两列分别求均值再相除，仅支持 `mean`。两种定义使用独立指标编号。与基线比较时以 `denominator` 直接指定同一行的基线列，`wins` 按 `direction` 统计严格胜次，平局不计，`relative_drop` 计算 `1 − 方法均值 / 基线均值`。其他降幅口径不能借用该编号。

## 逐面板核对

图按 `\label` 登记。`kind` 取 `illustration`（示意）、`measured`（真实观测）、`model`（模型输出）或 `truth`（已知真值）。混合图用 `mixed`，整图登记合成来源，各面板分别登记类型与来源。示意面板可省略来源。`asset` 必须与实际 `\includegraphics` 的文件参数相同。绘图程序只作证据，检查器不会执行。

上例 `layout.json` 保存 `{"sample_id":21,"split":"test","groups":[[1,3],[2,4]]}`。`expect` 核对指定顶层字段。`indices` 按原顺序将每一组重复两次，核对图内 TeX 的全部 `\vx_{整数}` 下标，预期为 `1,3,1,3,2,4,2,4`。只在这种对应关系明确时使用。复合图若有多个面板共用相同宏，改用逐面板的记录与成图对照。还需查看最终 PDF，确认配色、样本、分组成员、坐标变换、示意声明及展示单例与学习范围的区别。

## 如何判读

- 项目文件与登记的来源参与报告指纹，修改后旧复核失效。另可在协议、图或面板记录添加 `sha256` 固定其来源文件，在图或面板添加 `asset_sha256` 固定插图文件。
- 确认数字、协议、统计单位、指标、面板记录、下标或固定哈希矛盾时返回 `fail`。已登记的证据缺失、定位不唯一或无法重算时返回 `missing`。先修复并重跑。
- 未登记的实验和图件、重算一致后的科学可比性及真实图意均为 `review`。依据报告逐项核查原始记录、划分、训练预算、选点规则、指标推导、其他位置与成稿。计算只覆盖已登记且可解析的位置。未触及此类内容时可为 `na`。复核填写方式见[稿件记录](project.md)。
