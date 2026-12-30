# 匿名成稿与源码包

投稿版用 [finalize_paper.py](../../scripts/finalize_paper.py) 同时验收 PDF 和源码 ZIP。日常预览和局部修订按[离线核验](offline.md)处理。命令从技能根目录执行，路径换为实际位置。脚本不上传文件。

## 核包和复编

先用当前论文的入口和 PDF 检查现有候选包。省略 `--source-zip` 时自动从本地依赖构建。`--check-only` 只做预检，退出码 0 也不产生交付凭据。

```sh
python3 scripts/finalize_paper.py /paper/main.tex --check-only --source-zip /paper/candidate.zip
```

1. 只纳入入口可追踪的 TeX、书目、图件和本地模板依赖。现有 ZIP 的每个文件都必须与本地同名文件逐字节相同。入口应位于包根目录。多余目录项、重复路径、链接、私有资料、脚本、缺失依赖和旧图都会阻止交付。正式包会重新封装以移除机器相关的 ZIP 元数据。
2. [稿件记录](project.md) 的 `exclude` 也适用于文件名、源文和注释、图件 PDF 及成稿的可读文字。检查常见署名字段、个人目录、邮箱和 PDF 作者信息。需人工逐页核对位图、截图、图内签名、源文件注释、附件、链接及元数据。程序不做 OCR，也无法识别所有身份线索。完成后才能使用 `--anonymous-checked`。
3. 仅在确认本地 TeX、图件及模板可信时加 `--trust-tex`。脚本在临时目录解包，固定使用本机 pdfLaTeX，关闭 shell escape，必要时调用 BibTeX，检查最终日志并逐页比对文字、页面尺寸和 144 dpi 渲染。允许 PDF 时间戳不同。`--check-only --trust-tex` 可单独验证上述复编。临时目录不是安全沙箱。陌生稿件不要加此选项。脚本不执行项目构建脚本，也不接受自定义命令。
4. 依赖识别支持明确的本地路径。若稿件依赖动态生成、外部目录、其他引擎或自定义构建，保留为草稿并说明未检项。不能把无法复编当作成功。

需要固定提交文件集合时，在入口旁 `verification/paper.json` 中可选添加 `release.files`。路径相对该 JSON，清单必须与自动发现的依赖完全相同。下面的小稿只有三个文件。实际有模板或图件时一并列入。

```json
{
  "release": {
    "files": ["../main.tex", "../method.tex", "../references.bib"]
  }
}
```

## 正式交付

按[离线核验](offline.md)先完成本轮全稿复核，保留报告与人工证据。以下命令适用于修订稿。首次写作才用 `--new` 替换 `--baseline`。沿用原来的 `--kind`、`--year`、`--main-table`、`--directions`、`--ours`、`--project`、`--pdf` 和 `--log` 参数。使用现有候选包时也保留 `--source-zip`。

```sh
python3 scripts/finalize_paper.py /paper/main.tex \
  --baseline /before/main.tex --review /paper/verification/review.json \
  --trust-tex --anonymous-checked --out /paper/release-v1
```

正式入口使用默认规则重新运行全部适用项，不接受旧报告、`--only` 或替代规则。通过后才将临时产物整体移入新目录。`--out` 的父目录应已存在，每版使用新目录。失败保留上一版与当前草稿，按离线核验的退出码处理，修复后重验。

只提交 `paper.pdf` 和 `source.zip`。`receipt.json` 留在本地，记录全稿指纹、复核状态、匿名确认、页数、依赖及实际交付物的 SHA-256。发送前按 `outputs` 对照两个文件的哈希。重压缩、重编译或更换任何交付物后重新验收。凭据不能证明科学判断正确，技能也不能阻止绕开入口自行打包。
