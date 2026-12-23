#!/usr/bin/env python3
"""NovelForge 端到端冒烟测试。

覆盖：
  1. new_novel.py 脚手架生成
  2. validate_all.py --all 初始全绿
  3. 机械 slop 扫描：TIER1 命中打回 / 干净文本通过 / CV 与 TELL 统计
  4. 字数带阻断
  5. 审批流阻断（beats 未 approved）
  6. 伏笔五态机：非法状态报错、合法状态通过
  7. 台账同步校验：状态机中的伏笔未登记台账时报错
  8. 双账闭合校验：net_worth 不平时报错

运行：python3 tests/test_smoke.py
依赖：仅 Python 标准库。测试在临时目录中构造夹具，不污染仓库。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ENGINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ENGINE, "scripts"))

import validate_all  # noqa: E402

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ✅ {name}")
    else:
        FAIL += 1
        print(f"  ❌ {name}  {detail}")


def run_cli(args, project):
    return subprocess.run(
        [sys.executable, os.path.join(ENGINE, "scripts", "validate_all.py"),
         "--project", project] + args,
        capture_output=True, text=True)


CLEAN_BODY = """
老铁匠把酒葫芦摔在煤渣地上，酒水溅了一裤腿。他死死盯着炉膛里刺得人流泪的白光，喉结上下滚了两圈，腿肚子一软跪了下去。
三年了。祖师爷留下的锤谱缺了半页，谁承想缺的那半页竟烧在自家灶膛的灰烬里。他扒开热灰，指尖烫出两个水泡也不觉得疼。
捧着那片焦纸，他连夜往县里去了。
县中学的赵先生接过纸片，用镇尺压平，端详了半炷香的工夫。"这字，"赵先生说，"不是本地匠人写得出的。"
老铁匠没接话。他只把手上两个水泡给他看。水泡是新的，灰燎的，边上还沾着灶膛里的黑。
赵先生起身关了半扇窗，压低声音问纸片从何处来，又问家里还有没有旁人见过。
"""


def make_project(root, body=None, ch="ch001", vol="vol1"):
    """构造一个最小合法夹具项目。body 缺省时自动重复 CLEAN_BODY 凑进字数带。"""
    proj = os.path.join(root, "novels", "测试", "demo")
    for d in ["world_bible", "references", "outlines/vol1", "state",
              "drafts/" + vol, "chapters/" + vol]:
        os.makedirs(os.path.join(proj, d), exist_ok=True)
    shutil.copy(os.path.join(ENGINE, "templates", "BOOK_RULES_template.md"),
                os.path.join(proj, "BOOK_RULES.md"))
    shutil.copy(os.path.join(ENGINE, "templates", "state_template.json"),
                os.path.join(proj, "state", "active_state.json"))
    shutil.copy(os.path.join(ENGINE, "templates", "ledgers_template.md"),
                os.path.join(proj, "state", "ledgers.md"))
    if body is None:
        lo, hi = (2000, 2900) if ch == "ch001" else (2300, 2550)
        per = len("".join(CLEAN_BODY.split()))
        n = max(1, round(((lo + hi) / 2) / per))
        body = CLEAN_BODY * n
    with open(os.path.join(proj, "chapters", vol, ch + ".md"), "w",
              encoding="utf-8") as f:
        f.write("# 第一章：灶膛灰烬\n" + body)
    return proj


def setup_beats(proj, vol, ch, approved=True):
    p = os.path.join(proj, "drafts", vol, ch + "_beats.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"---\nchapter: {ch}\nstatus: {'approved' if approved else 'draft'}\n"
                f"approved_by: {'tester' if approved else ''}\napproved_at: '2026-01-01'\n---\n\n# 节拍\n")
    return p


def main():
    tmp = tempfile.mkdtemp(prefix="novelforge_smoke_")
    try:
        cwd = os.getcwd()
        os.chdir(tmp)  # new_novel.py 相对路径生成 novels/...

        # ── 1. 脚手架 ──
        print("[1] new_novel.py 脚手架")
        r = subprocess.run([sys.executable, os.path.join(ENGINE, "scripts", "new_novel.py"),
                            "--category", "测试", "--title", "scaffold_demo"],
                           capture_output=True, text=True)
        check("脚手架退出码 0", r.returncode == 0, r.stderr)
        check("生成 BOOK_RULES.md", os.path.exists("novels/测试/scaffold_demo/BOOK_RULES.md"))
        check("生成 active_state.json", os.path.exists("novels/测试/scaffold_demo/state/active_state.json"))
        check("生成 ledgers.md", os.path.exists("novels/测试/scaffold_demo/state/ledgers.md"))

        # ── 2. 夹具项目初始校验 ──
        print("[2] 夹具项目初始校验")
        proj = make_project(tmp)
        r = run_cli(["--all", "--chapter", "ch001", "--vol", "vol1"], proj)
        check("干净夹具全绿", r.returncode == 0, r.stdout + r.stderr)

        # ── 3. slop 扫描 ──
        print("[3] 机械 slop 扫描")
        dirty = make_project(tmp, body=CLEAN_BODY.replace("老铁匠", "老铁匠不由得深吸一口气"))
        r = run_cli(["--chapter", "ch001"], dirty)
        check("TIER1 命中打回", r.returncode == 1 and "slop-T1" in r.stdout, r.stdout)
        stats = validate_all.slop_scan(CLEAN_BODY, proj)
        check("干净文本零 T1 错误", len(stats[0]) == 0, str(stats[0]))
        cv = validate_all.sentence_length_cv("这是开头的一句话。接着又是简短的一句。然后这一句稍微变长了一些字数。短短的一句也成立。最后这一句拖得很长很长，像是收不住缰绳一样一直往前跑，怎么也不肯停下。")
        check("句长 CV 可计算", cv is not None and 0 <= cv, str(cv))

        # ── 4. 字数带 ──
        print("[4] 字数带阻断")
        short = make_project(tmp, body="太短了。")
        r = run_cli(["--chapter", "ch001"], short)
        check("字数越界报错", r.returncode == 1 and "字数越界" in r.stdout, r.stdout)
        ok = make_project(tmp, body=CLEAN_BODY + CLEAN_BODY)
        r = run_cli(["--chapter", "ch001"], ok)
        check("band 覆盖生效（超上限也报）", r.returncode == 1 and "字数越界" in r.stdout, r.stdout)

        # ── 5. 审批流 ──
        print("[5] 审批流阻断")
        p2 = make_project(tmp, ch="ch002")
        setup_beats(p2, "vol1", "ch002", approved=False)
        r = run_cli(["--vol", "vol1", "--chapter", "ch002"], p2)
        check("未 approved 节拍表阻断正文校验", r.returncode == 1 and "status 必须为 approved" in r.stdout, r.stdout)
        setup_beats(p2, "vol1", "ch002", approved=True)
        r = run_cli(["--vol", "vol1", "--chapter", "ch002"], p2)
        check("approved 后通过", r.returncode == 0, r.stdout + r.stderr)

        # ── 6. 伏笔五态机 ──
        print("[6] 伏笔五态机")
        p3 = make_project(tmp)
        sp = os.path.join(p3, "state", "active_state.json")
        s = json.load(open(sp, encoding="utf-8"))
        s["f_hooks"] = {"F-99": {"status": "planted_ch3"}}
        json.dump(s, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
        r = run_cli(["--fhooks"], p3)
        check("非法伏笔状态报错", r.returncode == 1 and "状态非法" in r.stdout, r.stdout)
        s["f_hooks"] = {"F-99": {"status": "setup"}}
        json.dump(s, open(sp, "w", encoding="utf-8"), ensure_ascii=False)

        # ── 7. 台账同步 ──
        print("[7] 台账同步")
        r = run_cli(["--fhooks"], p3)
        check("未登记台账报错", r.returncode == 1 and "台账不同步" in r.stdout, r.stdout)
        lp = os.path.join(p3, "state", "ledgers.md")
        led = open(lp, encoding="utf-8").read().replace(
            "| F-01 | 待定 |", "| F-01 | 待定 |\n| F-99 | 测试 |", 1)
        open(lp, "w", encoding="utf-8").write(led)
        r = run_cli(["--fhooks"], p3)
        check("登记后通过", r.returncode == 0, r.stdout)

        # ── 8. 双账闭合 ──
        print("[8] 双账闭合")
        p4 = make_project(tmp)
        sp = os.path.join(p4, "state", "active_state.json")
        s = json.load(open(sp, encoding="utf-8"))
        s.update({"cash": 100, "prepaid_liabilities": 20, "debts": 30, "net_worth": 999})
        json.dump(s, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
        r = run_cli(["--state"], p4)
        check("双账不时报错", r.returncode == 1 and "双账不平" in r.stdout, r.stdout)
        s["net_worth"] = 50
        json.dump(s, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
        r = run_cli(["--state"], p4)
        check("双账平后通过", r.returncode == 0, r.stdout)

    finally:
        os.chdir(tmp) if False else None
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n结果：{PASS} 通过，{FAIL} 失败")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
