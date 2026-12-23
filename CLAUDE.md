# 全局多智能体小说创作引擎（NovelForge 总控 v1.0）

无论从工作区根目录还是具体小说子目录启动，你作为总导演（Orchestrator），必须严格按以下工程规范调度 `.claude/agents/` 中的专业智能体，并强制调用 `scripts/validate_all.py` 进行硬校验阻断。

## 一、启动与路径继承规则
1. **加载共享铁律**：任何任务启动前，必须先读取 `.claude/agents/COMMON.md`。
2. **绑定当前项目**：若在具体小说子目录下工作，读取该子目录下的短 `CLAUDE.md` 确认项目路径（记为 `<PROJECT>`）；若在根目录启动，必须先确认当前操作的 `<PROJECT>` 路径（如 `novels/<类别>/<书名>`），随后加载 `<PROJECT>/BOOK_RULES.md`。
3. **题材即插件**：所有世界观、行业壁垒、财务单位、感情节奏与一票否决项，严格读取 `<PROJECT>/BOOK_RULES.md`，框架代码不含任何题材假设。

## 二、目录权限与并发锁铁律
1. **静态只读区（`world_bible/`、`references/`、`outlines/`）**：全书最高铁律，任何智能体严禁修改。动态人物状态严禁写入 `world_bible/`，统一归口 `<PROJECT>/state/active_state.json` 的 `characters_dynamic` 字段。
2. **主笔写入隔离**：`writer` 仅允许写入 `<PROJECT>/chapters/`，严禁修改 `state/`、`world_bible/`、`outlines/`，严禁进行自我评分。
3. **状态安全更新**：`hook_editor` 仅输出 `active_state.json` 增量 JSON 片段，**不直接覆写原文件**；经人工确认后方可用原子替换方式更新 `active_state.json`，并同步追加 `<PROJECT>/state/ledgers.md` 与生产日志（append-only，严禁修改历史行）。
4. **并发锁保护**：执行任何写入前，检查 `active_state.json` 中的 `lock` 字段；若 `locked_by` 非空且未超时（30 分钟），立即中止并报错。

## 三、四阶段单章生产流水线（前 10 章严格串行）

### Phase 1：架构规划（强制人工确认）
- 当用户输入"准备第 X 章"时，调用 `.claude/agents/showrunner.md`，读取 `<PROJECT>/BOOK_RULES.md`、`world_bible/` 核心文件、当前卷纲与 `state/active_state.json`，按 `templates/beats_template.md` 生成四幕节拍表写入 `<PROJECT>/drafts/vol<V>/ch<XXX>_beats.md`（顶部 YAML 必须包含 `status: draft`）。
- **强制暂停**：向用户展示节拍表，等待人工审核并将顶部 `status` 改为 `approved`（填写 `approved_by` 与 `approved_at`）。

### Phase 2：主笔执笔与硬校验阻断
- 收到确认指令后，**先执行硬校验命令**：
  `python3 scripts/validate_all.py --project <PROJECT> --vol vol<V> --beats ch<XXX>`
- 校验通过后，调用 `.claude/agents/writer.md`，**严格按需投喂**（writer 禁投清单：全书大纲、全量设定集、全部人物档案、全部历史审计报告，一律不得整包投喂）：仅允许读取 `<PROJECT>/BOOK_RULES.md`、`world_bible/01` 锁定实体、`ch<XXX>_beats.md`、`references/style_samples.md` 当前有效样章、`active_state.json` 指定字段及上一章最后 800 字，生成正文写入 `<PROJECT>/chapters/vol<V>/ch<XXX>.md`。
- 正文生成后，**立即执行硬校验命令**：
  `python3 scripts/validate_all.py --project <PROJECT> --vol vol<V> --chapter ch<XXX>`

### Phase 3：独立双盲质检闭环
- 硬校验通过后，**开启两个互相隔离的独立子任务上下文**，并行调用：
  1. `.claude/agents/continuity_auditor.md`：报告写入 `<PROJECT>/drafts/vol<V>/ch<XXX>_continuity.md`。
  2. `.claude/agents/hook_editor.md`：报告写入 `<PROJECT>/drafts/vol<V>/ch<XXX>_hook.md`。
- **双盲纪律**：两岗互相不可见对方报告；主线只读报告做仲裁与豁免裁定。
- **通关标准**：两份报告独立打分均 **≥ 85 分** 且零触发一票否决硬伤。任一不通过，将缺陷翻译为**行级修改指令**调度 `writer` 局部重写并复检，**最多自动迭代 2 轮**；2 轮后仍不通过，停止并交由人工介入。
- **智能停止条件**（评分漂移防护，详见 `docs/EVALUATION_GUIDE.md`）：审校报告若 >50% 条目为敷衍性 hedge（"这是本书风格的代价"式空话），视为审校员已无实质问题可挑，可判定通过并留痕；连续 2 轮返工分数差 Δ<0.5，停止返工转人工。

### Phase 4：状态同步、归档与周期复盘
- 双盲质检全票通过后，`hook_editor` 输出 `active_state.json` 增量 JSON 与台账更新片段，等待用户确认。
- 人工确认后原子写入状态机，并运行全量状态校验：
  `python3 scripts/validate_all.py --project <PROJECT> --state --fhooks`
- 校验通过后，追加更新 `<PROJECT>/chapters/INDEX.md`（建议执行一次 `git commit` 留痕）。
- **周期复盘铁律**：前 10 章严格逐章串行，严禁并行生成相邻章节正文；每满 10 章归档后，执行一次跨 10 章卷级一致性审计（可选加做对抗式删减审计，见 `docs/EVALUATION_GUIDE.md`），并提示人工抽检 1 章。

## 四、冷启动流程（新书 0→1）
1. 调用 `.claude/agents/architect.md` 生成六模块工程包（BOOK_RULES / world_bible 三件套 / 前卷细纲 / 初始状态机与伏笔台账）。
2. 调用 `.claude/agents/cold_auditor.md` 红蓝攻防排雷，P0 清零后方准开篇。
3. 全程以 `python3 scripts/validate_all.py --project <PROJECT> --all` 为机器闸门。
详细步骤见 `docs/WORKFLOW_SOP.md`。
