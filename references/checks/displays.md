# 逐图表验收

在 `verification/paper.json` 中用 LaTeX 标签登记图表，复用结果核对中的指标编号。下例只列与图表相关的字段。

```json
{
  "metrics": {
    "loss": {"name": "MSE", "direction": "min"},
    "acc": {"name": "Accuracy", "direction": "max"},
    "cov": {"name": "Coverage", "direction": "target", "target": 0.9},
    "ov": {"name": "Overlap", "direction": "descriptive"}
  },
  "displays": {
    "tab:main": {"role": "comparison", "ours": true, "metrics": ["loss", "acc"]},
    "fig:study": {"role": "comparison", "ours": true, "metrics": ["cov", "ov"], "ablation": true},
    "fig:method": {"role": "method", "ours": true, "metrics": []},
    "fig:input": {"role": "data", "ours": false, "metrics": []},
    "fig:cartoon": {"role": "illustration", "ours": false, "metrics": []}
  }
}
```

一次核对图表和主表排名可运行

```sh
python3 scripts/verify_paper.py /path/main.tex --only displays,tables --ours MyMethod --directions tab:main=min,max --out /tmp/paper-displays
```

## 如何看报告

- `displays` 扫描正文和附录的图表环境，列出环境外资源。已登记标签找不到会报缺失，未登记对象逐项审读。自定义宏生成的图表还须对照成稿目录核对实际数量。
- `--ours` 用于识别名称。读者可见的文字由 `results.displays.display_marker` 指定。图例、方法行或配置列需能直接辨认。图注、标签、文件名、底色不能替代标记。多面板可共享图例，须在成稿确认其覆盖范围。纯输入样例没有方法归属或评价方向时免标。
- 逐个检查列名或轴名附近的方向。可用 `MSE ↓`、`Accuracy ↑`、`Coverage (closer to 90% is better)`。描述量的变化方向和优劣无关。目标约束、容差、图例与双轴的对应需读图核实。消融登记 `ablation: true`，说明相对完整方法移除和保留的部分、其他变化和对应记录。
- 单元格的可见标记明确缺失、明确标反会失败。脚本只读当前环境的表格文字及其引用图件的 PDF 文字层。无文字层、复杂宏、目标不明或图中元素是否正确对应，按对象核对最终 PDF。报告中的文字命中不能证明图例无遮挡，也不能证明绘图数据正确。真实图件另外核对 `figure_sources`。
- `tables` 只对明确指定方向的单一比较集合自动判定名次。`--directions` 从方法列之后依次给出 `min`、`max`、`skip`。在主值、单位、样式和可比行明确时，最佳粗体、次佳下划线及其他误标均可触发失败。主值与误差分开读取。分组、参照、复杂宏或并列需回查未舍入主值和比较规则，浅底和标记的实际效果需看成稿。
