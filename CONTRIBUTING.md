# 贡献指南（CONTRIBUTING）

感谢关注 NovelForge！这是一个"Claude Code 主线编排 + 子智能体 + 确定性硬校验"的长篇小说工业流水线框架。欢迎以下几类贡献：

## 优先欢迎的贡献

1. **slop 模式库扩充**（`scripts/slop_patterns_cn.md`）：新增中文 AI 味正则模式。要求：
   - 附一行注释说明来源（实战判例 / 调研借鉴 / 平台规范）
   - TIER1（命中即打回）只收**几乎不可能是正常文学表达**的套话；拿不准的进 TIER2（聚类检测）或 TELL
   - 提交前自测：对一段正常人类文学文本跑 `validate_all.py --chapter`，确认零误伤
2. **题材插件模板**：用 `templates/BOOK_RULES_template.md` 跑通一个新题材（历史、科幻、悬疑……），把踩坑沉淀为模板修订建议
3. **审计岗 prompt 改进**：降低误报/漏报，或补强评分锚点
4. **文档修正**：SOP 歧义、步骤缺失、错别字

## 提交前自检

```bash
# 1. 语法与冒烟测试
python3 -m py_compile scripts/*.py
python3 tests/test_smoke.py          # 内置端到端夹具测试，全绿才算通过

# 2. 若改了 validate_all.py / slop_patterns_cn.md：跑一次误伤自测
#    找一段你自己写的正常文本，确认 TIER1 零命中、TELL 计数合理

# 3. 脱敏铁律：本仓库严禁出现任何具体小说内容（人物名、书名、桥段）。
#    提交示例时用"老铁匠""某城"这类通用占位。PR 里发现真实书稿内容会被要求修改。
```

## 提交规范

- commit message：`<type>: <一句话>`，type 取 `feat / fix / docs / refactor / test / chore`
- 一个 PR 聚焦一件事；prompt 类改动请附前后对比效果说明（对同一段测试文本的扫描/评分差异）
- 大改动（新增 agent、改流水线阶段）先开 Issue 讨论

## 环境要求

- Python ≥ 3.9（仅标准库，无第三方依赖；CI 在 3.11 / 3.13 上验证）
- Claude Code（子智能体调度）

## 许可

提交即表示同意以 [MIT License](LICENSE) 授权你的贡献。
