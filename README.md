# NovelForge · 多智能体长篇小说工业流水线（Claude Code 版）

> 从实战项目沉淀抽离的通用工程框架：主线编排 + 专业子智能体 + 事实底座 + 硬校验闸门。
> 适用于任何题材的长篇连载小说生产，不绑定任何具体作品。框架本身不含小说内容。

本仓库是一套**方法论 + 工具链**，核心思路：

1. **主线（Claude 会话）是编排器**，不是脚本——按 SOP 调度子 agent，每步有确定性锚点。
2. **双盲质检**：逻辑审计（A 岗）与节奏审校（B 岗）互相看不见对方报告，独立裁决，冲突由主线仲裁。
3. **事实底座**：伏笔账本 + 状态机 + 逐章预警区，让跨章错误无处藏身。
4. **确定性闸门**：`validate_all.py` 在 LLM 审查之前先用零 token 机械规则拦截硬伤（审批流、字数带、黑名单、双账平衡、伏笔台账同步、机械 slop 扫描）。
5. **人工确认门**：节拍表审批、状态落库、静态区写入必须人工放行（可按书授权自动化，但门的结构不变）。

## 目录结构

```
novel-forge/
├── CLAUDE.md                 ← 总控编排规则（复制/适配到工作区根目录）
├── .claude/agents/           ← 六个专业子智能体定义
│   ├── COMMON.md             ← 全体 agent 共享铁律（去AI味/字数带/语体档位/迭代红线）
│   ├── architect.md          ← 冷启动总架构师（0→1 立项，产出六模块工程包）
│   ├── cold_auditor.md       ← 立项红蓝攻防审校官（P0 清零才准开篇）
│   ├── showrunner.md         ← 单章四幕节拍规划师
│   ├── writer.md             ← 正文执笔引擎（严格按需投喂 + 写入隔离）
│   ├── continuity_auditor.md ← 双盲逻辑审计员（A 岗，只读）
│   └── hook_editor.md        ← 双盲节奏主编（B 岗，产出状态机增量）
├── contracts/
│   ├── agent_io_contract.md  ← 每个 agent 的读写白名单与禁区
│   └── state_schema.json     ← 状态机 JSON Schema（机器可校验）
├── templates/
│   ├── BOOK_RULES_template.md      ← 题材规则插件（7 模块，题材即插件）
│   ├── beats_template.md           ← 单章四幕节拍表模板
│   ├── audit_report_template.md    ← 双盲质检报告模板（含 new_facts 硬事实回流）
│   ├── volume_review_template.md   ← 卷级复盘三派工模板（删减诊断/读者面板/Elo）
│   ├── state_template.json         ← 状态机初始骨架
│   ├── ledgers_template.md         ← 伏笔台账初始骨架
│   └── register_gauge_template.md  ← 人物语体六档表模板（T0–T5）
├── writer_styles/            ← 可插拔文风基因包（按书挂载）
│   ├── style_urban_master.md
│   ├── style_maoni_banter.md
│   └── style_zhang_ailei_humanity.md
├── scripts/
│   ├── new_novel.py          ← 新书目录脚手架
│   ├── validate_all.py       ← 确定性硬校验闸门（含机械 slop 扫描）
│   ├── slop_patterns_cn.md   ← 中文 AI 味正则模式库（validate_all 数据源之一）
│   └── archive_rollover.py   ← 冷热状态迁移辅助（10 万字体量时用）
├── tests/
│   └── test_smoke.py         ← 端到端冒烟测试（CI 调用）
├── docs/
│   ├── WORKFLOW_SOP.md       ← 0→1 冷启动 + 工业化连载全流程手册
│   ├── EVALUATION_GUIDE.md   ← 评分校准锚点与停止条件（防分数膨胀）
│   └── RESEARCH_NOTES.md     ← 两个对标开源项目的调研结论与融合记录
└── README.md
```

## 五分钟接入一本新书

```bash
# 1. 建目录（在仓库根目录执行）
python3 scripts/new_novel.py --category <类别> --title <书名>

# 2. 填三件核心配置
#    - <书目录>/CLAUDE.md        书籍专属配置（挂载文风包、路径绑定）
#    - <书目录>/BOOK_RULES.md    按 templates/BOOK_RULES_template.md 填 7 模块
#    - <书目录>/world_bible/     世界观三件套（01 设定与人物时间线 / 02 行业五问与壁垒 / 03 分卷矩阵与红线）

# 3. 冷启动：调用 architect 生成六模块工程包 → cold_auditor 红蓝攻防 → P0 清零后人工放行

# 4. 逐章连载：在书目录启动 Claude Code，说"准备第 1 章"
```

## 单章生产流水线（四阶段）

```
Phase 1  showrunner 出节拍表(status:draft) ──→ 【人工审批 status:approved】
Phase 2  validate_all.py --beats 硬校验 ──→ writer 执笔 ──→ validate_all.py --chapter
Phase 3  双盲质检：continuity_auditor(A) ∥ hook_editor(B)
         通过标准：两份独立报告均 ≥85 分且零一票否决；不过 → 行级返工（上限 2 轮）
Phase 4  hook_editor 出状态机增量 JSON ──→ 【人工确认】原子落库 + 台账追加 + INDEX 更新
```

## 关键设计原则

1. **静态只读区**：`world_bible/`、`references/`、`outlines/` 全书最高铁律禁改；动态状态归口 `state/active_state.json`。
2. **写入隔离**：writer 只能写 `chapters/`；hook_editor 只输出增量 JSON 不覆写原文件；落库走原子替换。
3. **双账财务**：`net_worth = cash − prepaid_liabilities − debts`，每章机器校验闭合。
4. **伏笔五态机**：`setup → hinted → pending_payoff → paid_off / failed`（借鉴 Biz Novel Studio），台账与状态机双向同步校验。
5. **并发锁**：写入前检查 `lock` 字段，30 分钟超时保护。
6. **评分锚点**：审计员 9 分以上必须举出对标出版作品；AI 稿中位分就是 6；每个维度必附可逐字核验的最弱句引用（借鉴 autonovel）。
7. **机械 slop 前置**：正则扫描在双盲之前跑，纯命中直接打回，省一轮 LLM 质检（融合两项目之长）。
8. **智能停止条件**：审校意见 >50% 为敷衍 hedge → 审校员已无真问题可挑；连续 2 轮分数 Δ<0.5 → plateau 停（借鉴 autonovel）。
9. **语体六档**：人物对白档位（T0–T5）硬约束，无故越档记硬伤；支持"有剧情动因的合理学舌"例外。
10. **决策沉淀**：人工裁定与豁免写 `state/production_decisions.md`（正典覆盖层），不回改设定集。

## 适用边界

- ✅ 适用：结构化长篇叙事（网文连载、剧本、系列故事），任何"多角色质检闭环 + 状态机推进"的内容流水线。
- ❌ 不适用：单篇短文（编排开销不值）；无客观验收标准的纯创意发散。

## 许可与致谢

本框架以 [MIT License](LICENSE) 开源。方法论 Ideas 参考自两个开源项目的公开文档与实测数据（未复制任何代码）：
- [Biz Novel Studio (AI-Novel-Writing-Assistant)](https://github.com/ExplosiveCoderflome/AI-Novel-Writing-Assistant)：审校分层、伏笔五态机、writer 禁投清单、用量护栏思想。
- [NousResearch/autonovel](https://github.com/NousResearch/autonovel)：机械 slop 扫描、评分校准锚点、对抗式删减、读者面板、停止条件工程、实测数据。

欢迎贡献：见 [CONTRIBUTING.md](CONTRIBUTING.md)（slop 模式库扩充与题材插件是最高优先级）。
