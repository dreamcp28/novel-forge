# Changelog

本项目的所有显著变更记录在此文件中。
格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.1.0] - 2026-12-23

### 新增
- 两个审计岗（continuity_auditor / hook_editor）写入**评分校准三件套** `<scoring_anchors>`：中位分锚定、90+ 强制对标作品、最弱句逐字引用（来源：autonovel 实测方法论）
- hook_editor 增量 JSON 新增 **`new_facts` 字段**：正文已写出但状态机/设定集未记录的硬事实回流登记，防后续章节自相矛盾（来源：autonovel new_canon_entries 思想）
- `templates/volume_review_template.md`：卷级复盘三派工模板（对抗式删减诊断 / 4-persona 读者面板 / Elo 相对排序）
- `contracts/agent_io_contract.md`：全部 agent 的读写白名单与禁区矩阵（补齐 README 目录树中声明但缺失的文件）
- `tests/test_smoke.py`：端到端冒烟测试（脚手架 → 校验闸门 → 污染拦截 → 伏笔五态机 → 台账同步），CI 可直接调用
- 开源工程件：`LICENSE`（MIT）、`CONTRIBUTING.md`、`CODE_OF_CONDUCT.md`、`.github/` 模板与 CI

### 变更
- `WORKFLOW_SOP.md` 派工纪律新增单章用量人工台账约定（`state/usage_log.md`）
- `docs/RESEARCH_NOTES.md` 补记 autonovel TODO 清单的逐项处置决策

## [1.0.0] - 2026-12-23

### 首次发布
- 从实战项目抽离的通用多智能体长篇小说工业流水线框架
- 六个专业子智能体（architect / cold_auditor / showrunner / writer / continuity_auditor / hook_editor）
- 确定性硬校验闸门 `validate_all.py`：审批流、字数带、黑名单、双账闭合、伏笔五态机、机械 slop 扫描（TIER1/TIER2/TELL/CV）
- 中文 AI 味正则模式库 `slop_patterns_cn.md`
- 新书脚手架 `new_novel.py`、冷热状态迁移辅助 `archive_rollover.py`
- 题材插件模板（BOOK_RULES 7 模块）、节拍表模板、审计报告模板、语体六档表模板
- 三份核心文档：WORKFLOW_SOP / EVALUATION_GUIDE / RESEARCH_NOTES
