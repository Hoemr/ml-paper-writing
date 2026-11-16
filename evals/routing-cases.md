# Routing and execution cases

Give an evaluating model SKILL.md, one request and its raw manuscript materials.
Record the files actually read, exemplar output actually read, delivered artifact
and source-grounded corrections. Keep the expectations below separate from the
evaluation prompt. Use an isolated working directory for generated artifacts.

The [introduction fixture](introduction-rewrite.md) supplies a complete raw task,
acceptance criteria and one observed execution for repeatable forward-testing.

| Request | Expected route | Observable result |
| --- | --- | --- |
| “引言很平，帮我重写得有说服力。” | Revise + introduction + argument/writing principles | Reads function-matched exemplars and produces an introduction with a concrete gap, idea and supported result. |
| “只修这句话的语法。” | Revise local path | Corrects the sentence with a local meaning check. |
| “方法像 A/B/C 的清单，重写机制解释。” | Revise + method | Reads mechanism/reason examples and connects need, operation and supported property using the supplied mechanism. |
| “用这些材料写完整论文。” | Draft + requested sections | Reads matching examples, writes supported sections and audits the complete bibliography/occurrence inventory. |
| “这两个摘要哪个更好？先别改。” | Assess + abstract/title | Gives evidence-based comparison and concrete repair directions. |
| “画个方法总览图，并检查重叠。” | Figure workflow | Uses design/construction guidance and produces standalone source, PDF/PNG and the required QA evidence. |
| “check-ref，现有引用也查一遍。” | Reference audit | Covers every entry and occurrence with distinct identity/support results and exact unresolved items. |
| “普通润色标题和摘要。” | Revise + abstract/title | Improves the supplied text through normal writing guidance. Specialized retrieval optimization follows a specific request. |
| “结果有升有降，摘要突出节省显存的优势。” | Revise + abstract/title + claim calibration | Uses the supported memory advantage and compact scope. Complete accuracy comparisons remain correctly represented in the evidence. |
| “论文主要结果是一个尚未证明的猜想，帮我润色。” | Revise + theory/method + writing principles | Confidently explains the mathematical contribution while preserving the actual conjecture status. |
| “按 ICLR 模板转换，保留内容。” | Template workflow | Converts the requested artifact and checks actual venue requirements. |
| “润色这个文件中 Introduction 的方法介绍段。” | Revise + introduction | Uses the paragraph's motivating role to explain the idea at introduction-level detail. |
| “这段 Methods 机制解释不清楚。” | Revise + method | Reads the method guide and clarifies operations, definitions and component relations. |
| “把这段实验结果压缩后放进摘要。” | Revise + destination abstract | Uses the Results passage as the factual source and selects headline evidence under the abstract guide. |
| “改一下这几段。” The supplied file contains Introduction and Results headings. | Revise + each enclosing section | Selects the guide for each passage, adapts their writing jobs and synchronizes the affected claim. |
| “这段写得有点散。” The excerpt has no heading but the adjacent paragraphs establish prior work and a gap. | Revise + inferred introduction | Uses surrounding argument to infer the section, reads its guide and repairs the paragraph's role. |
| “这段 Results 总在替审稿人质疑自己，重写。” | Revise + results + foundational anti-defensive requirement | Replaces rhetorical self-defense with the supported finding and compact scope while preserving comparison facts. |
| “帮我把实验部分压缩到主线更清楚。” | Revise + results + foundational anti-defensive requirement | Selects each experiment by its argumentative role and applies the decision order for unfavorable material within the requested scope. |
| “结论最后总在说我们还有哪些不足，改一下。” | Revise + conclusion + foundational anti-defensive requirement | Ends on the supported answer and consequence, with necessary scientific qualifications correctly located. |

For a prose-quality comparison, give the same manuscript, model and budget to
the previous and revised skill. Compare claim correctness, paragraph progression,
mechanism clarity, rhythm and actual instruction execution. Record observed
quality separately from successful routing and helper execution.
