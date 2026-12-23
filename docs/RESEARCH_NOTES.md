# 对标项目调研与融合记录（2026-12-23）

本框架在实战流水线基础上，融合了两个开源项目调研中的可借鉴机制。仅借鉴**思想、阈值与实测数据**，未复制任何代码（autonovel 无 LICENSE，Biz Novel Studio 为 AGPL-3.0，均只作方法论参考）。

## 对标项目一：Biz Novel Studio（ExplosiveCoderflome/AI-Novel-Writing-Assistant）

图形化长篇生产引擎，3.8k stars，React + LangGraph + Prisma + Qdrant，v0.9.7（2026-12-21）活跃维护。

### 已融合
| 机制 | 来源位置 | 融合到 |
| --- | --- | --- |
| 审校分层（轻审校→full_audit 升级制） | `server/src/prompting/prompts/audit/` | `docs/EVALUATION_GUIDE.md`（思想）；本框架以"机械 slop 前置"实现同类分层 |
| evidenceQuote 强制逐字可核验（≤400 字符） | audit.prompts.ts | `.claude/agents/continuity_auditor.md`、`hook_editor.md`（后续可加）+ `docs/EVALUATION_GUIDE.md` |
| 伏笔五态机 setup/hinted/pending_payoff/paid_off/failed | `state.prompts.ts` | `scripts/validate_all.py --fhooks`（状态合法性机器校验）+ `templates/ledgers_template.md` |
| Writer 禁投清单（WRITER_FORBIDDEN_GROUPS） | `chapterContextBlocks.ts` | 根 `CLAUDE.md` Phase 2（严格按需投喂的负面清单） |
| 用量护栏思想（单章 token 上限 + 用量页） | README | 记录于本文件，暂未落地（Claude Code 无直接用量 API） |

### 未融合（理由）
- Web 工作台 / Electron / RAG / 多模型路由：与本框架"Claude Code + 文件系统"定位不符。
- AGPL 传染风险：只借鉴机制描述，不搬代码。

## 对标项目二：NousResearch/autonovel

karpathy/autoresearch 式全自动小说流水线，1.7k stars，Python，已产出 79k 词小说。⚠️ 无 LICENSE（默认保留所有权利），只借鉴思想与公开实测数据。

### 其 TODO 清单的处置（PIPELINE.md "WHAT NEEDS BUILDING FOR FULL AUTOMATION"，2026-12-23 核对）

| autonovel 待办 | 本框架处置 |
| --- | --- |
| run_pipeline.py 全自动编排器（含 plateau 检测） | **不建**：本框架的编排器就是 Claude 主线会话（见 README 设计原则 1），全自动编排与"人工确认门结构性存在"的定位冲突；plateau 检测已落在 `docs/EVALUATION_GUIDE.md` 第二节 + 根 `CLAUDE.md` Phase 3 智能停止条件 |
| gen_brief.py 自动生成返工简报 | **不建**：返工简报由主线把审计报告翻译为行级指令（SOP 派工纪律），LLM 主线本来就在环内，独立脚本反而多一跳 |
| apply_cuts.py 批量删减执行器 | **不做**：与"删减建议只诊断、采纳由人工裁定"的裁定权结构冲突（见 EVALUATION_GUIDE 第三节） |
| 清理 master 分支（合并工具/剥离故事内容/补 .env.example） | **已完成同类事项**：本框架从一开始就是脱敏抽离（`novels/` 永不入库，`.gitignore` 兜底），故事内容零残留 |
| voice_fingerprint / build_arc_summary / build_outline 等 | 对应能力由 showrunner（节拍）与 architect（卷纲）承担，无需移植 |

### 已融合
| 机制 | 来源位置 | 融合到 |
| --- | --- | --- |
| 机械 slop 扫描器（Tier1/2/3 + CV + TELL，零 token） | `evaluate.py slop_score()` | `scripts/slop_patterns_cn.md` + `validate_all.py slop_scan()`（中文重写，阈值借鉴：CV<0.3、T2 单段≥3 聚类、TELL≥3/≥6 分档） |
| 评分校准锚点（9+ 必须举对标作品 / 中位分 6 / 必附最弱句） | evaluate.py prompt | `docs/EVALUATION_GUIDE.md` 第一节 |
| 停止条件工程（>50% hedge 停 / Δ<0.5 plateau 停 / 3 轮同题=结构属性） | `review.py` + PIPELINE.md | 根 `CLAUDE.md` Phase 3 + `docs/EVALUATION_GUIDE.md` 第二节 |
| 对抗式删减（强制删 500 字分类诊断；OVER-EXPLAIN≈32%、REDUNDANT≈26%） | `adversarial_edit.py` | `docs/EVALUATION_GUIDE.md` 第三节（卷级复盘可选通道） |
| 4-persona 读者面板（只修 3/4 共识项） | `reader_panel.py` | `docs/EVALUATION_GUIDE.md` 第四节（人工抽检辅助） |
| Elo 锦标赛替代绝对打分 | `compare_chapters.py` | `docs/EVALUATION_GUIDE.md` 第五节 |
| new_canon_entries 硬事实回流 | evaluate.py 输出字段 | `hook_editor.md` 增量 JSON `new_facts` 字段（已落地，见待办清单） |

### 实测数据摘录（调参依据，出自 PIPELINE.md）
- 新鲜度衰减：ch1-6 分 > ch7+ 分；每卷开卷应向 writer 重申反模式清单。
- 扩写膨胀：重写稿比 brief 多产 ~30% 字数。
- 过度压缩陷阱：< 字数带下限的章必成新最弱章；甜点区 = 带中段。
- 打地鼠：最弱章轮换 2 次后必停。

## 本框架的差异化（两项目都没有的）

1. **人工确认门的结构性存在**：节拍审批、状态落库、静态区写入三道人工 gate，两项目都是全自动或半自动，没有把"人工裁决权"做成流水线结构。
2. **双盲隔离**：A/B 岗互不可见 + 主线仲裁，Biz Novel Studio 是单线审校分层，autonovel 是单裁判。
3. **双账财务机器闭合**：`net_worth = cash − prepaid − debts` 每章硬校验，两项目均无财务一致性机制。
4. **语体六档（T0–T5）**：人物对白档位硬约束 + "合理学舌"例外判定，两项目均无。
5. **题材即插件**：BOOK_RULES 7 模块把题材红线完全外置，框架零题材假设。

## 待办（下一轮迭代候选）

- [x] hook_editor 增量 JSON 增加 `new_facts` 字段（硬事实回流，来源 autonovel）→ 已落地：`hook_editor.md` output_contract + `audit_report_template.md` 第三节（2026-12-23）
- [x] continuity_auditor / hook_editor prompt 写入评分锚点三件套（对标作品/中位分/最弱句引用）→ 已落地：两个审计岗新增 `<scoring_anchors>` 节（2026-12-23）
- [x] 卷级复盘脚本化：对抗式删减 + 4-persona 面板的派工模板 → 已落地：`templates/volume_review_template.md`（2026-12-23）
- [x] 单章 token 用量观测（记录每次派工的调用规模，人工汇总）→ 已落地：`state/` 侧人工台账约定，见 `docs/WORKFLOW_SOP.md` 派工纪律（2026-12-23）
