# 质检审计报告（chXXX）
- **审计岗位**：continuity_auditor / hook_editor
- **综合评分**：XX / 100 分（≥85分且零一票否决硬伤为通过）
- **最终判定**：✅ 通过 / ❌ 打回重写

## 一、 一票否决红线核查
- [ ] 时空与日期连续性
- [ ] 人物数量与动态状态一致性
- [ ] 双账数学闭合（net_worth = cash - prepaid - debts）
- [ ] 技术/商业逻辑与壁垒层级不越级
- [ ] 去AI味黑名单与术语占比（≤30%）

## 二、 具体问题与必改指令（精确到段落）
1. 无，准予归档

## 三、 状态机增量 JSON 片段（仅 hook_editor 预判通过时输出）
```json
{
  "new_facts": [
    { "fact": "一句话硬事实", "evidence": "正文原句引用", "affects": "影响的字段/台账" }
  ]
}
```
> `new_facts`：正文已写出但 `active_state.json` 与 `world_bible/` 均未记录的硬事实，回流登记防后续章节自相矛盾；无则给空数组。
