# Agent I/O 契约（读写白名单与禁区）

> 每个 agent 的文件访问边界。主线派工时按此核对；agent 越权读写视为流水线事故。
> `R` = 只读，`W` = 可写，`—` = 禁止触碰。

| Agent | BOOK_RULES | world_bible/ | outlines/ | references/ | state/active_state.json | state/ledgers.md | drafts/ | chapters/ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| architect | R | W（仅冷启动） | W（仅冷启动） | — | W（仅冷启动初始化） | W（仅冷启动初始化） | — | — |
| cold_auditor | R | R | R | R | R | R | W（审计报告） | R |
| showrunner | R | R | R | R | R | R | W（节拍表） | R |
| writer | R | R（仅 01 锁定实体） | — | R（仅 style_samples） | R（仅指定字段） | — | — | W（仅本章正文） |
| continuity_auditor | R | R | R | R | R | R | W（审计报告） | R |
| hook_editor | R | R | R | R | —（只输出增量 JSON 片段） | R（只输出追加行） | W（审校报告） | R |
| 主线（Orchestrator） | R | R | R | R | W（人工确认后原子替换） | W（append-only） | R | R |

## 通用禁区（所有 agent）

1. **静态只读区**（`world_bible/`、`references/`、`outlines/`）冷启动 architect 之外任何人禁写。
2. **append-only 文件**（`state/ledgers.md`、生产日志、`state/production_decisions.md`、`state/usage_log.md`）：只允许追加，严禁修改或删除历史行。
3. **并发锁**：任何写 `active_state.json` 的动作前检查 `lock` 字段；`locked_by` 非空且未超时（30 分钟）立即中止。
4. **自我评分禁令**：writer 不得给自己的正文打分；质检权专属双盲两岗。
5. **双盲禁令**：continuity_auditor 与 hook_editor 不得读取对方报告，主线仲裁前不得向任一方泄露对方意见。
