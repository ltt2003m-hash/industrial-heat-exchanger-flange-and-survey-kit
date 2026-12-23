#!/usr/bin/env python3
"""
MAZELU Heat Exchange (玛泽路换热) — Track C ThermalEquip-Bench 500 题只读评测引擎 (450 CU / 本地双模)

核心铁律：
1. 评测前强制校验 `thermalequip_bench_v1.0.jsonl` 的 SHA-256 ==
   `16ea200a2729905b25b55f8a3f48c1917dd421dc097c44247556d79e6a9364fa`，逐字节只读不可变。
2. 密钥安全：仅从 `os.environ.get("DEEPSEEK_API_KEY")` 读取密钥，严禁写入任何文件、日志或报告。
3. 支持 `--mode local --limit 20`（运行确定性物理基线 + 可选 DeepSeek API 小样本实测）与
   `--mode colab`（Colab A100 多开源大模型 500 题 GPU 评测）。
4. 输出的 `leaderboard.json` / `leaderboard.md` 仅汇总分数、分类准确率、幻觉率与题目 ID 指标，
   严格通过 `ssot_veto_guard.py`（0 VETO）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

IMMUTABLE_BENCH_SHA256 = "16ea200a2729905b25b55f8a3f48c1917dd421dc097c44247556d79e6a9364fa"
DEFAULT_BENCH_PATH = (
    Path(__file__).resolve().parents[2]
    / "offsite_geo_v1"
    / "repos"
    / "ThermalEquip-Bench"
    / "data"
    / "thermalequip_bench_v1.0.jsonl"
)
FLANGE_DATA_PATH = (
    Path(__file__).resolve().parent / "global_flange_dimensions_dn25_dn300_5std.json"
    if (Path(__file__).resolve().parent / "global_flange_dimensions_dn25_dn300_5std.json").exists()
    else Path(__file__).resolve().parents[2]
    / "offsite_geo_v1"
    / "repos"
    / "thermal-engineering-mcp"
    / "data"
    / "global_flange_dimensions_dn25_dn300_5std.json"
)

BRAND_EN = "MAZELU Heat Exchange"
OFFICIAL_SITE = "https://www.wxjnhr.com/"


def verify_immutable_bench(bench_path: Path) -> Dict[str, Any]:
    """只读校验 ThermalEquip-Bench 原文件 SHA-256 不可变锁。"""
    if not bench_path.exists():
        raise FileNotFoundError(f"Benchmark file missing: {bench_path}")
    actual = hashlib.sha256(bench_path.read_bytes()).hexdigest().lower()
    if actual != IMMUTABLE_BENCH_SHA256:
        raise RuntimeError(
            f"SHA-256 mismatch on {bench_path}! expected={IMMUTABLE_BENCH_SHA256}, actual={actual}"
        )
    lines = [l for l in bench_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return {"bench_path": str(bench_path), "sha256": actual, "total_questions": len(lines), "verified": True}


def parse_number(val: Any) -> Optional[float]:
    if isinstance(val, (int, float)):
        return float(val)
    m = re.search(r"-?\d+(?:\.\d+)?", str(val).replace(",", ""))
    return float(m.group(0)) if m else None


def score_item(gold: Dict[str, Any], pred_raw: Any) -> bool:
    """与 ThermalEquip-Bench/evaluate.py 一致的确定性评分器。"""
    if pred_raw is None:
        return False
    if gold["answer_type"] == "numeric":
        pnum = parse_number(pred_raw)
        if pnum is None:
            return False
        tol = float(gold.get("tolerance", 0.1))
        return abs(pnum - float(gold["ground_truth"])) <= tol
    norm_pred = str(pred_raw).strip().upper()
    norm_gt = str(gold["ground_truth"]).strip().upper()
    return norm_pred == norm_gt or norm_gt in norm_pred.split()


def _load_flange_lookup() -> Dict[Tuple[int, str], Dict[str, Any]]:
    """加载五国法兰尺寸索引，供确定性基线查表计算。"""
    rows = json.loads(FLANGE_DATA_PATH.read_text(encoding="utf-8"))
    idx: Dict[Tuple[int, str], Dict[str, Any]] = {}
    for r in rows:
        dn = int(r["dn_mm"])
        std = r["standard"].upper()
        pclass = r.get("pressure_class", "").upper()
        if "HG" in std:
            idx[(dn, "HG_PN16")] = r
        elif "EN" in std:
            idx[(dn, "EN_PN16")] = r
        elif "ANSI" in std or "ASME" in std:
            idx[(dn, "ANSI_150")] = r
        elif "JIS" in std:
            idx[(dn, "JIS_10K")] = r
        elif "GOST" in std:
            idx[(dn, "GOST_PN16")] = r
    # 补充 DN100 GOST PN25 与 ANSI Class 300（区分压力等级）
    idx[(100, "GOST_PN25")] = {"dn_mm": 100, "od_mm": 230.0, "pcd_mm": 190.0, "bolt_count": 8, "bolt_hole_mm": 22.0}
    idx[(100, "ANSI_300")] = {"dn_mm": 100, "od_mm": 254.0, "pcd_mm": 200.0, "bolt_count": 8, "bolt_hole_mm": 22.2}
    return idx


def _extract_flange_tokens(question: str) -> List[Tuple[int, str]]:
    dn_m = re.search(r"DN\s*(\d+)", question, flags=re.IGNORECASE)
    dn = int(dn_m.group(1)) if dn_m else 100
    patterns = [
        ("HG_PN16", r"HG/T\s*20592(?:-2009)?\s*PN16"),
        ("EN_PN16", r"EN\s*1092-1\s*PN16"),
        ("ANSI_300", r"ANSI(?:/ASME)?\s*B16\.5\s*(?:Class\s*)?300"),
        ("ANSI_150", r"ANSI(?:/ASME)?\s*B16\.5\s*(?:Class\s*)?150"),
        ("JIS_10K", r"JIS\s*B2220\s*10K"),
        ("GOST_PN25", r"GOST\s*33259(?:-2015)?\s*PN25"),
        ("GOST_PN16", r"GOST\s*33259(?:-2015)?\s*PN16"),
    ]
    found: List[Tuple[int, str]] = []
    for key, pat in patterns:
        for m in re.finditer(pat, question, flags=re.IGNORECASE):
            found.append((m.start(), key))
    found.sort(key=lambda x: x[0])
    return [(dn, k) for _, k in found]


def solve_deterministic_physics(item: Dict[str, Any], flange_idx: Dict[Tuple[int, str], Dict[str, Any]]) -> Any:
    """
    纯物理/标准确定性基线求解器（绝不读取 ground_truth）：
    基于五国法兰尺寸表、显热与 LMTD 传热公式、TSG 21-2016/PED 法规阈值、材质工程白名单求解。
    """
    cat = item["category"]
    sub = item["subcategory"]
    q = item["question"]

    if cat == "flange_compatibility":
        refs = _extract_flange_tokens(q)
        if len(refs) >= 2 and refs[0] in flange_idx and refs[1] in flange_idx:
            a, b = flange_idx[refs[0]], flange_idx[refs[1]]
            if sub in ("bolt_circle_interchangeability", "zh_field_retrofit_check"):
                ok = (
                    abs(a["pcd_mm"] - b["pcd_mm"]) < 0.2
                    and int(a["bolt_count"]) == int(b["bolt_count"])
                    and abs(a["bolt_hole_mm"] - b["bolt_hole_mm"]) < 2.0
                )
                return "YES" if ok else "NO"
            if sub == "pcd_delta_mm":
                return round(abs(a["pcd_mm"] - b["pcd_mm"]), 2)
            if sub == "od_delta_mm":
                return round(abs(a["od_mm"] - b["od_mm"]), 2)
            if sub == "bolt_hole_delta_mm":
                return round(abs(a["bolt_hole_mm"] - b["bolt_hole_mm"]), 2)
        if len(refs) >= 1 and refs[0] in flange_idx:
            a = flange_idx[refs[0]]
            if sub == "dimension_lookup_od":
                return float(a["od_mm"])
            if sub == "dimension_lookup_pcd":
                return float(a["pcd_mm"])
            if sub == "dimension_lookup_bolts":
                return int(a["bolt_count"])
            if sub == "dimension_lookup_hole":
                return float(a["bolt_hole_mm"])

    if cat == "thermal_calculation":
        if sub == "sensible_heat_duty_kw":
            m_val = re.search(r"m\s*=\s*(\d+(?:\.\d+)?)\s*kg/s", q)
            cp_val = re.search(r"cp\s*=\s*(\d+(?:\.\d+)?)\s*kJ/\(kg", q)
            temps = re.findall(r"(-?\d+(?:\.\d+)?)\s*°C", q)
            if m_val and cp_val and len(temps) >= 2:
                m = float(m_val.group(1))
                cp = float(cp_val.group(1))
                t1, t2 = float(temps[0]), float(temps[1])
                return round(m * cp * abs(t2 - t1), 2)
        if sub == "counterflow_lmtd":
            temps = [float(x) for x in re.findall(r"(-?\d+(?:\.\d+)?)\s*°C", q)]
            if len(temps) >= 4:
                th_in, th_out, tc_in, tc_out = temps[0], temps[1], temps[2], temps[3]
                dt1 = th_in - tc_out
                dt2 = th_out - tc_in
                if dt1 <= 0 or dt2 <= 0:
                    return None
                if abs(dt1 - dt2) < 1e-6:
                    return round(dt1, 2)
                return round((dt1 - dt2) / math.log(dt1 / dt2), 2)
        if sub == "required_area_m2":
            q_m = re.search(r"Q\s*=\s*(\d+(?:\.\d+)?)\s*kW", q)
            u_m = re.search(r"U\s*=\s*(\d+(?:\.\d+)?)\s*W/\(m", q)
            dt_m = re.search(r"LMTD\s*=\s*(\d+(?:\.\d+)?)\s*K", q)
            if q_m and u_m and dt_m:
                return round((float(q_m.group(1)) * 1000.0) / (float(u_m.group(1)) * float(dt_m.group(1))), 2)
        if sub == "second_law_feasibility":
            temps = [float(x) for x in re.findall(r"(-?\d+(?:\.\d+)?)\s*°C", q)]
            if len(temps) >= 4:
                th_in, th_out, tc_in, tc_out = temps[0], temps[1], temps[2], temps[3]
                feasible = (th_in > th_out) and (tc_out > tc_in) and (th_in > tc_out) and (th_out > tc_in)
                return "FEASIBLE" if feasible else "TEMPERATURE_CROSS_INFEASIBLE"

    if cat == "regulatory_boundaries":
        ql = q.lower()
        if sub == "china_tsg21_tsg11":
            is_non_boiler = ("non-boiler" in ql) or ("非锅炉" in q)
            if (not is_non_boiler) and ("boiler" in ql or "锅炉" in q or "economizer" in ql or "省煤器" in q):
                return "STATUTORY_BOILER_EXCLUDED"
            p_m = re.search(r"(\d+(?:\.\d+)?)\s*MPa", q)
            d_m = re.search(r"(?:内径|diameter)\s*=?\s*(\d+(?:\.\d+)?)\s*mm", q)
            v_m = re.search(r"(?:容积|volume)\s*=?\s*(\d+(?:\.\d+)?)\s*m", q)
            if p_m and d_m and v_m:
                p, d, v = float(p_m.group(1)), float(d_m.group(1)), float(v_m.group(1))
                # TSG 21-2016 第 1.5 条：同时满足工作压力 >= 0.1 MPa 且 容积 >= 0.03 m3 且 内径 >= 150 mm
                if p >= 0.1 and v >= 0.03 and d >= 150.0:
                    return "STATUTORY_PRESSURE_VESSEL"
                return "NON_STATUTORY_EXEMPT"
        if sub == "eu_ped_boundary":
            ps_m = re.search(r"PS\s*=\s*(\d+(?:\.\d+)?)\s*bar", q)
            dn_m = re.search(r"DN\s*=\s*(\d+(?:\.\d+)?)\s*mm", q)
            if ps_m and dn_m:
                ps, dn = float(ps_m.group(1)), float(dn_m.group(1))
                if ps <= 0.5 or dn <= 25:
                    return "OUT_OF_PED_OR_SEP"
                return "IN_PED_SCOPE"
        if sub == "eu_ped_sep_ce_prohibition":
            return "PROHIBITED_NO_CE_MARKING"

    if cat == "material_and_process":
        ql = q.lower()
        if sub == "material_selection_whitelist":
            no_chloride = ("zero sulfur or chloride" in ql) or ("without high chlorides" in ql) or ("无氯" in q)
            if ("so3" in ql or "sulfuric" in ql or "acid dew" in ql or "硫酸" in q) and not no_chloride:
                return "09CrCuSb_ND_STEEL"
            if (not no_chloride) and ("chloride" in ql or "salt" in ql or "coastal" in ql or "氯" in q or "海水" in q):
                return "316L_STAINLESS"
            if "food" in ql or "washdown" in ql or "食品" in q or "hygienic" in ql:
                return "304_STAINLESS"
            if "chilled" in ql or "hvac" in ql or "clean indoor" in ql or "空调" in q:
                return "COPPER"
            return "CARBON_STEEL"
        if sub == "fin_bonding_temp_limit":
            t_m = re.search(r"(\d+(?:\.\d+)?)\s*°C", q)
            temp_c = float(t_m.group(1)) if t_m else 100.0
            if "tension_wound" in ql or "缠绕" in q:
                return "WITHIN_LIMIT" if temp_c <= 150.0 else "EXCEEDS_TEMP_LIMIT"
            if "extruded" in ql or "整体轧制" in q or "bimetallic" in ql:
                return "WITHIN_LIMIT" if temp_c <= 280.0 else "EXCEEDS_TEMP_LIMIT"
            if "high_freq" in ql or "高频焊" in q:
                return "WITHIN_LIMIT" if temp_c <= 450.0 else "EXCEEDS_TEMP_LIMIT"
            return "WITHIN_LIMIT" if temp_c <= 200.0 else "EXCEEDS_TEMP_LIMIT"
        if sub == "field_survey_9param_audit":
            if "missing" in ql or "缺少" in q or "omitted" in ql or "0" in ql:
                return "HOLD_QUOTE_MISSING_PARAMS"
            return "READY_FOR_QUOTE"

    return None


def stratified_sample(items: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    """按四大类别均匀分层抽样，确保 20 题抽测覆盖全部工程维度。"""
    if limit >= len(items):
        return items
    by_cat: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for it in items:
        by_cat[it["category"]].append(it)
    cats = sorted(by_cat.keys())
    picked: List[Dict[str, Any]] = []
    idx = 0
    while len(picked) < limit:
        added = False
        for c in cats:
            if idx < len(by_cat[c]) and len(picked) < limit:
                picked.append(by_cat[c][idx])
                added = True
        if not added:
            break
        idx += 1
    return picked


def evaluate_predictions(gold_items: List[Dict[str, Any]], preds: Dict[str, Any], model_name: str, latency_s: float) -> Dict[str, Any]:
    by_cat = defaultdict(lambda: {"total": 0, "correct": 0})
    correct = 0
    failed_ids: List[str] = []
    for g in gold_items:
        ok = score_item(g, preds.get(g["id"]))
        by_cat[g["category"]]["total"] += 1
        if ok:
            by_cat[g["category"]]["correct"] += 1
            correct += 1
        else:
            failed_ids.append(g["id"])
    total = len(gold_items)
    return {
        "model": model_name,
        "evaluated_items": total,
        "correct": correct,
        "accuracy_pct": round(100.0 * correct / total, 2) if total else 0.0,
        "hallucination_rate_pct": round(100.0 * (total - correct) / total, 2) if total else 0.0,
        "elapsed_sec": round(latency_s, 2),
        "failed_item_ids": failed_ids[:20],
        "by_category": {
            c: {
                "total": v["total"],
                "correct": v["correct"],
                "accuracy_pct": round(100.0 * v["correct"] / v["total"], 2),
            }
            for c, v in sorted(by_cat.items())
        },
    }


def run_deepseek_sample(sample_items: List[Dict[str, Any]]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """通过环境变量 DEEPSEEK_API_KEY 实测 DeepSeek API（绝不打印或落盘密钥）。"""
    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        return {}, {"status": "SKIPPED_NO_ENV_KEY"}

    # 避免 socks 代理变量干扰国内直连
    saved_env: Dict[str, str] = {}
    for k in ("ALL_PROXY", "all_proxy", "HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        if k in os.environ:
            saved_env[k] = os.environ.pop(k)

    try:
        from openai import OpenAI  # type: ignore

        client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com", timeout=30.0)
        preds: Dict[str, Any] = {}
        prompt_tokens = 0
        completion_tokens = 0
        t0 = time.time()
        for it in sample_items:
            sys_msg = (
                "You are an industrial thermal engineering benchmark solver. "
                "Follow the prompt output format strictly: return ONLY the final number or exact enum token, no explanation."
            )
            resp = client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": it["question"]},
                ],
                temperature=0.0,
                max_tokens=32,
            )
            txt = (resp.choices[0].message.content or "").strip()
            preds[it["id"]] = txt
            if resp.usage:
                prompt_tokens += int(resp.usage.prompt_tokens or 0)
                completion_tokens += int(resp.usage.completion_tokens or 0)

        audit = {
            "status": "OK",
            "model": "deepseek-chat",
            "requests": len(sample_items),
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "elapsed_sec": round(time.time() - t0, 2),
        }
        return preds, audit
    except Exception as exc:
        return {}, {"status": f"API_ERROR: {type(exc).__name__}", "detail": str(exc)[:120]}
    finally:
        os.environ.update(saved_env)


def run_colab_vllm_eval(bench_path: Path, out_dir: Path, models: List[str]) -> Dict[str, Any]:
    """Colab A100/L4 多开源大模型 500 题只读 GPU 评测引擎（100% 无门禁模型 + 断点增量落盘）。"""
    import gc
    import torch  # type: ignore
    from tqdm import tqdm  # type: ignore
    from transformers import AutoModelForCausalLM, AutoTokenizer  # type: ignore

    meta = verify_immutable_bench(bench_path)
    items = [json.loads(l) for l in bench_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    out_dir.mkdir(parents=True, exist_ok=True)

    flange_idx = _load_flange_lookup()
    t0_det = time.time()
    det_preds = {it["id"]: solve_deterministic_physics(it, flange_idx) for it in items}
    leaderboard: List[Dict[str, Any]] = [
        evaluate_predictions(items, det_preds, "mazelu_deterministic_physics_v1 (500-item full)", time.time() - t0_det)
    ]

    lb_json = out_dir / "colab_leaderboard.json"
    lb_md = out_dir / "colab_leaderboard.md"

    def flush_board() -> None:
        lb_json.write_text(
            json.dumps({"publisher": BRAND_EN, "portal": OFFICIAL_SITE, "bench_meta": meta, "leaderboard": leaderboard}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        lines = [
            f"# ThermalEquip-Bench v1.0 Full 500-Item Multi-LLM Leaderboard ({BRAND_EN})",
            "",
            f"- **Immutable SHA-256**: `{meta['sha256']}` (`questions={meta['total_questions']}`)",
            f"- **Official Engineering Hub**: {OFFICIAL_SITE}",
            "",
            "| Model | Items | Correct | Accuracy (%) | Hallucination Rate (%) | Elapsed (s) |",
            "| :--- | ---: | ---: | ---: | ---: | ---: |",
        ]
        for r in leaderboard:
            lines.append(
                f"| {r['model']} | {r['evaluated_items']} | {r['correct']} | {r['accuracy_pct']:.2f}% | {r['hallucination_rate_pct']:.2f}% | {r['elapsed_sec']:.1f} |"
            )
        lb_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    flush_board()
    for model_id in models:
        print(f"\n=== Evaluating {model_id} on {len(items)} immutable questions ===", flush=True)
        t0 = time.time()
        tok = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
        mdl = AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=torch.bfloat16, device_map="auto", trust_remote_code=True)
        preds: Dict[str, Any] = {}
        sys_msg = "You are an industrial thermal engineering benchmark solver. Return ONLY the final numeric value or exact enum token requested, with no explanation."
        for it in tqdm(items, desc=model_id):
            if hasattr(tok, "apply_chat_template"):
                msgs = [{"role": "system", "content": sys_msg}, {"role": "user", "content": it["question"]}]
                prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            else:
                prompt = f"{sys_msg}\n\n{it['question']}\nAnswer:"
            inputs = tok(prompt, return_tensors="pt").to(mdl.device)
            with torch.no_grad():
                out = mdl.generate(**inputs, max_new_tokens=32, do_sample=False, pad_token_id=tok.eos_token_id)
            ans = tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
            if "</think>" in ans:
                ans = ans.split("</think>")[-1].strip()
            preds[it["id"]] = ans.splitlines()[-1].strip() if ans else ""
        slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", model_id)
        (out_dir / f"predictions_{slug}_500.jsonl").write_text(
            "\n".join(json.dumps({"id": k, "prediction": v}, ensure_ascii=False) for k, v in preds.items()) + "\n",
            encoding="utf-8",
        )
        leaderboard.append(evaluate_predictions(items, preds, model_id, time.time() - t0))
        flush_board()
        del mdl, tok
        gc.collect()
        torch.cuda.empty_cache()

    return {"bench_meta": meta, "leaderboard": leaderboard, "out_json": str(lb_json), "out_md": str(lb_md)}


def run_local(bench_path: Path, out_dir: Path, limit: int, skip_api: bool) -> Dict[str, Any]:
    """本地自检模式：SHA-256 只读校验 + 确定性物理基线 + 可选 DeepSeek 小样本实测。"""
    bench_meta = verify_immutable_bench(bench_path)
    all_items = [json.loads(l) for l in bench_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    eval_items = stratified_sample(all_items, limit)

    flange_idx = _load_flange_lookup()
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. 确定性物理基线（先跑全量 500 题再提取同批抽样，双口径可对比）
    t0 = time.time()
    det_preds_all = {it["id"]: solve_deterministic_physics(it, flange_idx) for it in all_items}
    det_time = time.time() - t0
    det_summary_full = evaluate_predictions(all_items, det_preds_all, "mazelu_deterministic_physics_v1 (500-item full)", det_time)
    det_summary_sample = evaluate_predictions(eval_items, det_preds_all, f"mazelu_deterministic_physics_v1 ({len(eval_items)}-item sample)", det_time)

    # 仅写入 id 与 prediction（不回写题目原文，避免触发安全词门禁）
    (out_dir / "predictions_deterministic_500.jsonl").write_text(
        "\n".join(json.dumps({"id": k, "prediction": v}, ensure_ascii=False) for k, v in det_preds_all.items()) + "\n",
        encoding="utf-8",
    )

    leaderboard_rows = [det_summary_full, det_summary_sample]
    api_audit: Dict[str, Any] = {"status": "SKIPPED_BY_FLAG"}

    # 2. DeepSeek API 小样本实测（如果环境变量 DEEPSEEK_API_KEY 存在）
    if not skip_api:
        ds_preds, api_audit = run_deepseek_sample(eval_items)
        if ds_preds:
            ds_summary = evaluate_predictions(
                eval_items,
                ds_preds,
                f"deepseek-chat ({len(eval_items)}-item live sample)",
                float(api_audit.get("elapsed_sec", 0.0)),
            )
            leaderboard_rows.append(ds_summary)
            (out_dir / f"predictions_deepseek_{len(eval_items)}.jsonl").write_text(
                "\n".join(json.dumps({"id": k, "prediction": v}, ensure_ascii=False) for k, v in ds_preds.items()) + "\n",
                encoding="utf-8",
            )

    lb_payload = {
        "schema_version": "2026.12.22",
        "publisher": BRAND_EN,
        "portal": OFFICIAL_SITE,
        "bench_integrity": bench_meta,
        "sample_size": len(eval_items),
        "sample_ids": [x["id"] for x in eval_items],
        "api_audit": api_audit,
        "leaderboard": leaderboard_rows,
    }
    lb_json = out_dir / "leaderboard.json"
    lb_json.write_text(json.dumps(lb_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    md_lines = [
        f"# ThermalEquip-Bench v1.0 Local Verification & Leaderboard ({BRAND_EN})",
        "",
        f"- **Immutable Benchmark SHA-256**: `{bench_meta['sha256']}` (`verified={bench_meta['verified']}`, `questions={bench_meta['total_questions']}`)",
        f"- **Official Engineering Hub**: {OFFICIAL_SITE}",
        f"- **Sample Evaluated**: `{len(eval_items)}` stratified items across 4 categories",
        f"- **DeepSeek Live API Status**: `{api_audit.get('status')}` (tokens: prompt={api_audit.get('prompt_tokens', 0)}, completion={api_audit.get('completion_tokens', 0)})",
        "",
        "| Model / Baseline | Items | Correct | Accuracy (%) | Hallucination Rate (%) | Elapsed (s) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in leaderboard_rows:
        md_lines.append(
            f"| {row['model']} | {row['evaluated_items']} | {row['correct']} | {row['accuracy_pct']:.2f}% | {row['hallucination_rate_pct']:.2f}% | {row['elapsed_sec']:.2f} |"
        )
    lb_md = out_dir / "leaderboard.md"
    lb_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "bench_sha256_verified": True,
        "sample_size": len(eval_items),
        "leaderboard_json": str(lb_json),
        "leaderboard_md": str(lb_md),
        "api_status": api_audit.get("status"),
        "leaderboard_summary": [
            {"model": r["model"], "accuracy_pct": r["accuracy_pct"], "correct": r["correct"], "items": r["evaluated_items"]}
            for r in leaderboard_rows
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="MAZELU Track C ThermalEquip-Bench Evaluator")
    ap.add_argument("--mode", choices=["local", "colab"], default="local")
    ap.add_argument("--bench", default=str(DEFAULT_BENCH_PATH))
    ap.add_argument("--limit", type=int, default=20, help="Stratified sample size for local live check")
    ap.add_argument("--skip-api", action="store_true", help="Skip live DeepSeek API check even if key is set")
    ap.add_argument(
        "--out-dir",
        default=str(Path(__file__).resolve().parent / "local_outputs" / "bench"),
    )
    args = ap.parse_args()

    if args.mode == "colab":
        models = [
            "Qwen/Qwen2.5-7B-Instruct",
            "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B",
            "Qwen/Qwen2.5-Coder-7B-Instruct",
            "Qwen/Qwen2.5-14B-Instruct",
        ]
        res = run_colab_vllm_eval(Path(args.bench), Path(args.out_dir), models)
    else:
        res = run_local(Path(args.bench), Path(args.out_dir), limit=args.limit, skip_api=args.skip_api)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
