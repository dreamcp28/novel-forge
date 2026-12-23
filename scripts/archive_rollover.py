#!/usr/bin/env python3
"""NovelForge：冷热状态迁移辅助（10 万字+ 体量时使用）。

用法:
    python3 scripts/archive_rollover.py --project novels/<类别>/<书名>

原则：已兑现超过 10 章的 F 线、退场超过 20 章的龙套，迁移到 archive_state.json，
保持 active_state.json 上下文轻量化。本脚本仅列出迁移候选，不自动写文件——
迁移必须人工确认后手工执行（或由主线在授权下原子替换）。
"""
import argparse
import json
import os


def main():
    ap = argparse.ArgumentParser(description="冷热状态迁移辅助")
    ap.add_argument("--project", required=True)
    args = ap.parse_args()
    state_p = os.path.join(args.project, "state", "active_state.json")
    archive_p = os.path.join(args.project, "state", "archive_state.json")
    if not os.path.exists(state_p):
        print("缺少 active_state.json")
        return
    try:
        s = json.load(open(state_p, encoding="utf-8"))
    except Exception as e:
        print(f"active_state.json 解析失败: {e}")
        return

    cur_ch = s.get("chapter", "")
    m = None
    if isinstance(cur_ch, str) and cur_ch.startswith("ch"):
        try:
            m = int(cur_ch[2:])
        except ValueError:
            m = None

    print(f"当前章节: {cur_ch}")
    print("--- 伏笔迁移候选（paid_off 且兑现超过 10 章）---")
    fh = s.get("f_hooks") or {}
    candidates = 0
    for fid, meta in fh.items():
        st = meta.get("status") if isinstance(meta, dict) else str(meta)
        if st in ("paid_off", "已引爆", "已兑现"):
            paid_at = None
            if isinstance(meta, dict):
                paid_at = meta.get("paid_off_chapter") or meta.get("paid_off_at")
            print(f"  {fid}: status={st}, paid_at={paid_at}  → 检查是否已超 10 章")
            candidates += 1
    if not candidates:
        print("  （无）")
    print("\n请在人工确认后，将确认迁移的条目移入 state/archive_state.json，")
    print(f"并从 active_state.json 移除（归档文件: {archive_p}）。")
    print("迁移后运行: python3 scripts/validate_all.py --project", args.project, "--state --fhooks")


if __name__ == "__main__":
    main()
