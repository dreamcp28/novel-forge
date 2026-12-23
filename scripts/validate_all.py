import argparse
import json
import math
import os
import re
import sys


# ---------------------------------------------------------------------------
# 去 AI 味黑名单（词面精确匹配）
# ---------------------------------------------------------------------------

def load_banned_words(project_dir):
    banned = [
        "眼中闪过一丝精芒", "眼中闪过精芒", "嘴角勾起一抹邪魅", "嘴角勾起一抹冷笑",
        "空气仿佛凝固了", "众人都惊呆了", "心中掀起了惊涛骇浪", "不容置疑",
        "深不可测", "缓缓开口", "淡淡地说道", "与此同时", "值得一提的是"
    ]
    bw = os.path.join(project_dir, "references", "banned_words.md")
    if os.path.exists(bw):
        with open(bw, encoding="utf-8") as f:
            for line in f:
                w = line.strip().lstrip("- ").strip()
                if w and not w.startswith("#"):
                    banned.append(w)
    return list(set(banned))


# ---------------------------------------------------------------------------
# 机械 slop 扫描器（零 token，双盲质检前置）
# 模式库：scripts/slop_patterns_cn.md（TIER1 / TIER2 / TELL 三节）
# 思想借鉴 NousResearch/autonovel evaluate.py（仅方法论，未复制代码），中文语境适配。
# ---------------------------------------------------------------------------

def load_slop_patterns(engine_dir=None):
    """从模式库加载三节正则。engine_dir 为本仓库根目录（scripts/ 的上级）。"""
    if engine_dir is None:
        engine_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(engine_dir, "scripts", "slop_patterns_cn.md")
    patterns = {"TIER1": [], "TIER2": [], "TELL": []}
    section = None
    if not os.path.exists(path):
        return patterns
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r"^\[(TIER1|TIER2|TELL)\]$", line)
            if m:
                section = m.group(1)
                continue
            if section:
                try:
                    patterns[section].append(re.compile(line))
                except re.error:
                    pass  # 容错：坏正则跳过，不阻塞校验
    return patterns


def sentence_length_cv(text):
    """句长变异系数：越低 = 句长越均匀 = AI 味信号（借鉴 autonovel，阈值 0.3）。"""
    sents = [s for s in re.split(r"[。！？!?]+", text) if len(s.strip()) >= 4]
    if len(sents) < 5:
        return None
    lens = [len(s) for s in sents]
    mean = sum(lens) / len(lens)
    if mean == 0:
        return None
    var = sum((x - mean) ** 2 for x in lens) / len(lens)
    return math.sqrt(var) / mean


def slop_scan(body, project_dir, engine_dir=None, mode="hard"):
    """
    机械 slop 扫描。返回 (errors, warnings, stats)。
    mode="hard"  : TIER1 命中 → error（打回）；用于双盲前置闸门。
    mode="report": 只输出 warnings 与统计，不产生 error（供卷级复盘参考）。
    """
    errors, warnings = [], []
    patterns = load_slop_patterns(engine_dir)

    # TIER1：命中即打回
    for pat in patterns["TIER1"]:
        hits = pat.findall(body)
        if hits:
            errors.append(f"[slop-T1] 命中 AI 套话正则 '{pat.pattern}'（{len(hits)} 次）")

    # TIER2：按段聚类，单段 ≥3 个不同命中才记违规
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    tier2_cluster = 0
    for para in paragraphs:
        distinct = {p.pattern for p in patterns["TIER2"] if p.search(para)}
        if len(distinct) >= 3:
            tier2_cluster += 1
            if mode == "hard":
                errors.append(f"[slop-T2] 单段聚集 {len(distinct)} 类 AI 高频词（'{sorted(distinct)[0]}' 等）")
    if tier2_cluster and mode != "hard":
        warnings.append(f"[slop-T2] {tier2_cluster} 个段落存在 AI 高频词聚集")

    # TELL：情绪直述计数惩罚（≥3 次报 warning，≥6 次升级 error）
    tell_count = sum(len(p.findall(body)) for p in patterns["TELL"])
    if tell_count >= 6:
        (errors if mode == "hard" else warnings).append(
            f"[slop-TELL] 情绪直述/结构套话 {tell_count} 处（≥6 阈值）")
    elif tell_count >= 3:
        warnings.append(f"[slop-TELL] 情绪直述/结构套话 {tell_count} 处（3-5，提示区间）")

    # 句长均匀度（CV < 0.3 报警）
    cv = sentence_length_cv(body)
    if cv is not None and cv < 0.3:
        warnings.append(f"[slop-CV] 句长变异系数 {cv:.2f} < 0.3（句式过于均匀，建议混入短句）")

    stats = {"tier2_clusters": tier2_cluster, "tell_count": tell_count,
             "sentence_cv": round(cv, 3) if cv is not None else None}
    return errors, warnings, stats


# ---------------------------------------------------------------------------
# BOOK_RULES 解析与既有校验
# ---------------------------------------------------------------------------

def parse_book_rules(project_dir):
    rules_path = os.path.join(project_dir, "BOOK_RULES.md")
    if not os.path.exists(rules_path):
        return None, ["缺少 BOOK_RULES.md 文件"]
    content = open(rules_path, encoding="utf-8").read()
    required_sections = [
        "## 1. 时代与硬红线",
        "## 2. 核心生产力与壁垒",
        "## 3. 语言转译规则",
        "## 4. 感情与配角系统",
        "## 5. 双账财务与资源单位",
        "## 6. 伏笔与实体规范",
        "## 7. 专属一票否决清单"
    ]
    errors = []
    for sec in required_sections:
        if sec not in content:
            errors.append(f"BOOK_RULES.md 缺少必填模块: {sec}")
    forbidden_terms = []
    m = re.search(r"forbidden_terms:\s*\[(.*?)\]", content, re.S)
    if m:
        for x in m.group(1).split(","):
            x = x.strip().strip("'").strip('"')
            if x:
                forbidden_terms.append(x)
    bands = {}
    for key in ("chapter_length_range", "ch001_length_range"):
        bm = re.search(key + r":\s*\[?\s*(\d+)\s*[,，\-~]\s*(\d+)\s*\]?", content)
        if bm:
            lo, hi = int(bm.group(1)), int(bm.group(2))
            if lo >= hi:
                errors.append(f"BOOK_RULES.md {key} 配置无效: {lo}-{hi}（下限必须小于上限）")
            else:
                bands[key] = (lo, hi)
    return {"content": content, "forbidden_terms": forbidden_terms, "bands": bands}, errors


def check_beats(project_dir, vol, ch_id):
    p = os.path.join(project_dir, "drafts", vol, f"{ch_id}_beats.md")
    if not os.path.exists(p):
        return [f"节拍表不存在: {p}"]
    text = open(p, encoding="utf-8").read()
    errs = []
    if not re.search(r"status:\s*approved", text):
        errs.append(f"审批阻断：{ch_id}_beats.md status 必须为 approved")
    m = re.search(r"approved_by:\s*[\"']?([^\"'\n]+)[\"']?", text)
    if not m or not m.group(1).strip():
        errs.append(f"审批阻断：{ch_id}_beats.md 缺少 approved_by 审批人留痕")
    return errs


def check_chapter(project_dir, vol, ch_id, band=None, slop="hard", engine_dir=None):
    errs = [] if ch_id == "ch001" else check_beats(project_dir, vol, ch_id)
    p = os.path.join(project_dir, "chapters", vol, f"{ch_id}.md")
    if not os.path.exists(p):
        return errs + [f"正文不存在: {p}"]
    text = open(p, encoding="utf-8").read()
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines or not lines[0].startswith("#"):
        errs.append("格式错误：正文第一行必须为 # 章节标题")
    body = "\n".join(lines[1:]) if len(lines) > 1 else ""
    cnt = len(re.sub(r"\s+", "", body))
    rules, r_errs = parse_book_rules(project_dir)
    errs.extend(r_errs)
    lo, hi = (2000, 2900) if ch_id == "ch001" else (2300, 2550)
    if rules:
        cfg = rules.get("bands", {}).get("ch001_length_range" if ch_id == "ch001" else "chapter_length_range")
        if cfg:
            lo, hi = cfg
    if band:
        lo, hi = band
    if not (lo <= cnt <= hi):
        errs.append(f"字数越界：当前有效字数 {cnt}，允许区间 [{lo}, {hi}]")
    for w in load_banned_words(project_dir):
        if w and w in body:
            errs.append(f"命中去AI味黑名单词：'{w}'")
    if rules:
        for term in rules["forbidden_terms"]:
            if term and term in body:
                errs.append(f"命中题材禁词：'{term}'")
    # 机械 slop 扫描（TIER1 硬阻断 / report 模式只提示）
    if slop in ("hard", "report"):
        s_errs, s_warns, _ = slop_scan(body, project_dir, engine_dir, mode=slop)
        errs.extend(s_errs)
        for w in s_warns:
            print(f"  ⚠️ [slop提示] {w}")
    return errs


def check_state(project_dir):
    p = os.path.join(project_dir, "state", "active_state.json")
    if not os.path.exists(p):
        return ["缺少 state/active_state.json"]
    try:
        s = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        return [f"active_state.json JSON 语法错误: {e}"]
    errs = []
    req = [
        "chapter", "status", "date", "cash", "prepaid_liabilities",
        "net_worth", "debts", "inventory", "f_hooks",
        "characters_dynamic", "lock", "last_800_summary", "new_entities_ref"
    ]
    for k in req:
        if k not in s:
            errs.append(f"active_state.json 缺少必填字段: {k}")
    cash = s.get("cash", 0)
    prepaid = s.get("prepaid_liabilities", 0)
    debts = s.get("debts", 0)
    nw = s.get("net_worth", 0)
    if abs(nw - (cash - prepaid - debts)) > 0.01:
        errs.append(f"双账不平：net_worth({nw}) != cash({cash}) - prepaid({prepaid}) - debts({debts})")
    lock = s.get("lock") or {}
    if lock.get("locked_by"):
        errs.append(f"并发锁警告：当前状态正被 '{lock.get('locked_by')}' 于 {lock.get('locked_at')} 锁定")
    return errs


# 伏笔五态机合法状态（借鉴 Biz Novel Studio）
FORESHADOW_STATES = {"setup", "hinted", "pending_payoff", "paid_off", "failed"}


def check_fhooks(project_dir):
    ledgers = os.path.join(project_dir, "state", "ledgers.md")
    state_p = os.path.join(project_dir, "state", "active_state.json")
    errs = []
    if not os.path.exists(ledgers):
        return ["缺少 state/ledgers.md"]
    text = open(ledgers, encoding="utf-8").read()
    if os.path.exists(state_p):
        try:
            s = json.load(open(state_p, encoding="utf-8"))
        except Exception:
            return ["active_state.json 无法解析"]
        for fid, meta in (s.get("f_hooks") or {}).items():
            if f"| {fid} |" not in text:
                errs.append(f"伏笔台账不同步：active_state 中的 {fid} 未在 state/ledgers.md 表格中登记")
            # 五态机状态合法性（meta 为 dict 且带 status 时校验；兼容旧版纯字符串值）
            if isinstance(meta, dict):
                st = str(meta.get("status", "")).strip().lower()
                if st and st not in FORESHADOW_STATES:
                    errs.append(f"伏笔 {fid} 状态非法：'{st}'（合法五态：{'/'.join(sorted(FORESHADOW_STATES))}）")
    return errs


def main():
    ap = argparse.ArgumentParser(description="NovelForge 硬校验工具")
    ap.add_argument("--project", required=True)
    ap.add_argument("--vol", default="vol1")
    ap.add_argument("--beats")
    ap.add_argument("--chapter")
    ap.add_argument("--band", default=None, help="字数带覆盖 lo-hi（如 2000-2900）；优先级：--band > BOOK_RULES 的 chapter_length_range / ch001_length_range > 脚本默认 (2000,2900)/(2300,2550)")
    ap.add_argument("--slop", choices=["hard", "report", "off"], default="hard",
                    help="机械 slop 扫描模式：hard=TIER1 命中即打回（默认）；report=只提示；off=关闭")
    ap.add_argument("--state", action="store_true")
    ap.add_argument("--fhooks", action="store_true")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    all_errors = []
    band = None
    if args.band:
        try:
            band = tuple(int(x) for x in args.band.split("-"))
        except ValueError:
            all_errors.append(f"--band 格式错误: {args.band}（应为 lo-hi）")
            band = None
    if args.beats:
        all_errors.extend(check_beats(args.project, args.vol, args.beats))
    if args.chapter:
        all_errors.extend(check_chapter(args.project, args.vol, args.chapter, band, slop=args.slop))
    if args.state or args.all:
        all_errors.extend(check_state(args.project))
    if args.fhooks or args.all:
        all_errors.extend(check_fhooks(args.project))
    if args.all:
        _, r_errs = parse_book_rules(args.project)
        all_errors.extend(r_errs)
    if all_errors:
        print("❌ [硬校验失败] 发现以下阻断性问题：")
        for idx, err in enumerate(all_errors, 1):
            print(f"  {idx}. {err}")
        sys.exit(1)
    print("✅ [硬校验通过] 所有确定性规则校验无误！")
    sys.exit(0)


if __name__ == "__main__":
    main()
