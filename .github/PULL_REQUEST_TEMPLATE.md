## 变更说明
<!-- 一句话说清改了什么、为什么 -->

## 变更类型
- [ ] slop 模式库（scripts/slop_patterns_cn.md）
- [ ] 校验器（scripts/validate_all.py）
- [ ] agent prompt（.claude/agents/）
- [ ] 模板 / 契约（templates/ contracts/）
- [ ] 文档
- [ ] 测试 / CI
- [ ] 其他

## 自检清单
- [ ] `python3 tests/test_smoke.py` 全绿
- [ ] `python -m py_compile scripts/*.py` 通过
- [ ] **脱敏确认**：本 PR 不含任何真实小说内容、人物名、书名、个人信息
- [ ] slop 模式改动已做误伤自测（正常文学文本零误伤）
- [ ] 如有行为变更，已更新 CHANGELOG.md
