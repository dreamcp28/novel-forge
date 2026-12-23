#!/usr/bin/env python3
"""NovelForge：初始化一本新小说工程目录。

用法:
    python3 scripts/new_novel.py --category <类别> --title <书名>

产出:
    novels/<类别>/<书名>/ 下的标准目录骨架 + 空白配置文件。
    随后按 templates/ 填充 BOOK_RULES.md、world_bible 三件套、state 初始文件。
"""
import argparse
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser(description="初始化一本新小说工程目录")
    ap.add_argument("--category", required=True)
    ap.add_argument("--title", required=True)
    args = ap.parse_args()
    base = Path("novels") / args.category / args.title
    for d in ["world_bible", "references/research", "outlines/vol1", "state", "drafts/vol1", "chapters/vol1"]:
        (base / d).mkdir(parents=True, exist_ok=True)

    # 书级 CLAUDE.md（路径绑定 + 文风挂载点）
    book_claude = base / "CLAUDE.md"
    if not book_claude.exists():
        book_claude.write_text(
            "# 本书专属配置：暂定名（定名后更新）\n\n"
            "- **小说类别**：" + args.category + "\n"
            "- **挂载文风基因**：严格读取并执行 `writer_styles/<文风包>.md`（从本仓库 writer_styles/ 选择或自建）\n"
            "- **设定集路径**：本目录下的 `world_bible/`\n"
            "- **工作流指令**：严格遵守本仓库根 `CLAUDE.md` 定义的四阶段流水线\n",
            encoding="utf-8")

    # BOOK_RULES 从模板复制
    br = base / "BOOK_RULES.md"
    if not br.exists():
        tpl = ENGINE / "templates" / "BOOK_RULES_template.md"
        if tpl.exists():
            br.write_text(tpl.read_text(encoding="utf-8"), encoding="utf-8")

    # 状态机与台账从模板复制
    for src, dst in [("state_template.json", "state/active_state.json"),
                     ("ledgers_template.md", "state/ledgers.md")]:
        s = ENGINE / "templates" / src
        d = base / dst
        if s.exists() and not d.exists():
            d.write_text(s.read_text(encoding="utf-8"), encoding="utf-8")

    # 空参考文件
    for f in ["style_samples.md", "domain_knowledge.md"]:
        p = base / "references" / f
        p.touch(exist_ok=True)

    print(f"✅ 新书工程已创建: {base}")
    print("👉 下一步:")
    print("   1. 填充 BOOK_RULES.md（7 模块题材插件）")
    print("   2. 调用 architect 生成 world_bible 三件套与前卷细纲")
    print("   3. python3 scripts/validate_all.py --project", str(base), "--all")


if __name__ == "__main__":
    main()
