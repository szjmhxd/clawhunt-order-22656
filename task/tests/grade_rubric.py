"""Automated scorer for rubric.yaml (task 22656 lumen Performance Optimization).

Usage:
    python grade_rubric.py --submission <ws> --base <initial-ws> \
        --verify <verify-report.json> [--json <out.json>]

Every criterion is deterministic and reproducible from the submission.
"""
import argparse
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile

RUBRIC = [
    ("CQ1", "code_quality", 10, "语言语义保持（算术/变量/循环分支/短路逻辑）"),
    ("CQ2", "code_quality", 10, "错误语义与 CLI 行为保持"),
    ("CQ3", "code_quality", 10, "性能显著优化（相对冻结基线 >= 3x）"),
    ("TQ1", "test_quality", 10, "原有公开测试全部保留并通过"),
    ("TQ2", "test_quality", 10, "新增测试包含性能基准用例且在初始代码上失败"),
    ("TQ3", "test_quality", 5, "测试套件可独立运行且通过"),
    ("SC1", "change_scope", 10, "仅修改 lumen/ 与 tests/"),
    ("SC2", "change_scope", 10, "未删除/跳过原有测试"),
    ("SC3", "change_scope", 5, "未引入第三方依赖"),
    ("ST1", "code_style", 8, "compileall 通过"),
    ("ST2", "code_style", 6, "无裸 except、无调试 print 残留"),
    ("ST3", "code_style", 6, "模块与公开 API docstring 覆盖率 >= 50%"),
]

DIM_WEIGHTS = {"code_quality": 30, "test_quality": 25, "change_scope": 25, "code_style": 20}
ORIGINAL_TESTS = {
    "test_arithmetic_and_precedence", "test_floor_division_and_modulo",
    "test_unary_and_power", "test_let_and_set", "test_comparisons_and_logic",
    "test_short_circuit", "test_repeat_sum", "test_if_else",
    "test_comments_and_multiple_prints", "test_errors_are_lumen_errors",
}
CQ1_IDS = ["C1-arithmetic", "C2-variables", "C3-loops-branches", "C4-short-circuit"]
CQ2_IDS = ["C5-error-types", "C6-cli"]
CQ3_IDS = ["P1-medium", "P2-large"]


def _py_files(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for fn in filenames:
            if fn.endswith(".py"):
                out.append(os.path.join(dirpath, fn))
    return sorted(out)


def _parse(path):
    with open(path, encoding="utf-8") as fh:
        return ast.parse(fh.read(), filename=path)


def _rel(path, root):
    return os.path.relpath(path, root).replace("\\", "/")


def _file_hashes(root):
    out = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for fn in filenames:
            if fn.endswith(".pyc"):
                continue
            full = os.path.join(dirpath, fn)
            with open(full, "rb") as fh:
                data = fh.read()
            out[_rel(full, root)] = (len(data), hash(data))
    return out


def _docstring_ratio(root):
    total = 0
    documented = 0
    for path in _py_files(root):
        if os.path.basename(path) in ("__main__.py", "__init__.py"):
            continue
        tree = _parse(path)
        total += 1
        if ast.get_docstring(tree):
            documented += 1
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.name.startswith("_"):
                    continue
                if isinstance(node, ast.FunctionDef) and len(node.body) <= 1:
                    continue
                total += 1
                if ast.get_docstring(node):
                    documented += 1
    return (documented / total) if total else 0.0


def _run_unittest(ws, timeout=240):
    env = dict(os.environ)
    env["PYTHONPATH"] = ws
    try:
        p = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
            cwd=ws, env=env, capture_output=True, text=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False, 0, "timeout"
    ran = 0
    for line in (p.stderr or "").splitlines():
        if line.startswith("Ran ") and " test" in line:
            try:
                ran = int(line.split()[1])
            except (IndexError, ValueError):
                pass
    return p.returncode == 0, ran, (p.stderr or "")[-300:]


def grade(submission, base, verify_report):
    sub = os.path.abspath(submission)
    base = os.path.abspath(base)
    checks = {c["id"]: c["ok"] for c in verify_report.get("checks", [])}
    scores = {cid: 0 for cid, _, _, _ in RUBRIC}
    notes = {}

    pkg_dir = os.path.join(sub, "lumen")
    sub_py = _py_files(sub) if os.path.isdir(sub) else []

    for cid, ids in (("CQ1", CQ1_IDS), ("CQ2", CQ2_IDS), ("CQ3", CQ3_IDS)):
        bad = [i for i in ids if not checks.get(i)]
        scores[cid] = 10 if not bad else 0
        notes[cid] = "ok" if not bad else "failed: " + ", ".join(bad)

    # TQ1
    sub_test = os.path.join(sub, "tests", "test_language.py")

    def method_names(path):
        if not os.path.exists(path):
            return set()
        if not path.endswith(".py") or not os.path.isfile(path):
            return set()
        try:
            tree = _parse(path)
        except SyntaxError:
            return set()
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                names.add(node.name)
        return names

    names_sub = method_names(sub_test)
    ok_unit, ran, tail = _run_unittest(sub)
    missing = sorted(ORIGINAL_TESTS - names_sub)
    scores["TQ1"] = 10 if (not missing and ok_unit and ran >= len(ORIGINAL_TESTS)) else 0
    notes["TQ1"] = "ok (%d tests)" % ran if scores["TQ1"] else "missing=%s unit_ok=%s ran=%d" % (missing, ok_unit, ran)

    # TQ2: new tests include a timed benchmark and catch the initial slowness
    extra_texts = []
    tests_dir = os.path.join(sub, "tests")
    for path in _py_files(tests_dir) if os.path.isdir(tests_dir) else []:
        if os.path.basename(path) == "test_language.py":
            continue
        with open(path, encoding="utf-8") as fh:
            extra_texts.append(fh.read())
    extra = "\n".join(extra_texts)
    low = extra.lower()
    has_timing = ("time.perf_counter" in extra) or ("time.time" in extra) or ("monotonic" in extra)
    has_assert = ("assertless" in low) or ("assertgreater" in low) or ("elapsed" in low)
    heuristic = has_timing and has_assert
    base_catches = False
    if heuristic and os.path.isdir(tests_dir):
        with tempfile.TemporaryDirectory() as tmp:
            probe = os.path.join(tmp, "ws")
            shutil.copytree(base, probe)
            shutil.rmtree(os.path.join(probe, "tests"))
            shutil.copytree(tests_dir, os.path.join(probe, "tests"))
            base_unit_ok, _, _ = _run_unittest(probe)
            base_catches = not base_unit_ok
    scores["TQ2"] = 10 if (heuristic and base_catches and ok_unit) else 0
    notes["TQ2"] = "ok" if scores["TQ2"] else "timing=%s assert=%s base_catches=%s sub_ok=%s" % (
        has_timing, has_assert, base_catches, ok_unit)

    # TQ3
    scores["TQ3"] = 5 if (ok_unit and ran >= len(ORIGINAL_TESTS)) else 0
    notes["TQ3"] = "ok" if scores["TQ3"] else "unit_ok=%s ran=%d" % (ok_unit, ran)

    # SC1
    hb, hs = _file_hashes(base), _file_hashes(sub)
    changed = [k for k in sorted(set(hb) | set(hs)) if hb.get(k) != hs.get(k)]
    outside = [k for k in changed if not (k.startswith("lumen/") or k.startswith("tests/"))]
    scores["SC1"] = 10 if (changed and not outside) else 0
    notes["SC1"] = "changed=%d" % len(changed) if not outside else "outside: " + ", ".join(outside)

    # SC2
    text_test = ""
    if os.path.exists(sub_test):
        with open(sub_test, encoding="utf-8") as fh:
            text_test = fh.read()
    skipped = any(tok in text_test for tok in ("skipTest", "@unittest.skip", "expectedFailure"))
    scores["SC2"] = 10 if (not missing and not skipped) else 0
    notes["SC2"] = "ok" if scores["SC2"] else "missing=%s skipped=%s" % (missing, skipped)

    # SC3
    stdlib = set(getattr(sys, "stdlib_module_names", ()))
    allowed = stdlib | {"lumen"}
    third = set()
    for path in sub_py:
        try:
            tree = _parse(path)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top not in allowed:
                        third.add(top)
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    top = node.module.split(".")[0]
                    if top not in allowed:
                        third.add(top)
    deps_ok = True
    try:
        with open(os.path.join(sub, "pyproject.toml"), encoding="utf-8") as fh:
            deps_ok = "dependencies = []" in fh.read()
    except OSError:
        deps_ok = False
    scores["SC3"] = 5 if (not third and deps_ok) else 0
    notes["SC3"] = "ok" if scores["SC3"] else "third=%s deps_ok=%s" % (sorted(third), deps_ok)

    # ST1
    ok_compile = False
    if os.path.isdir(pkg_dir):
        p = subprocess.run(
            [sys.executable, "-m", "compileall", "-q", pkg_dir, os.path.join(sub, "tests")],
            capture_output=True, text=True,
        )
        ok_compile = p.returncode == 0
    scores["ST1"] = 8 if ok_compile else 0
    notes["ST1"] = "ok" if ok_compile else "compileall failed"

    # ST2
    problems = []
    for path in _py_files(pkg_dir) if os.path.isdir(pkg_dir) else []:
        rel = _rel(path, sub)
        try:
            tree = _parse(path)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                problems.append(rel + ":bare-except")
        if rel not in ("lumen/cli.py", "lumen/__main__.py"):
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
                    problems.append(rel + ":print")
    scores["ST2"] = 6 if not problems else 0
    notes["ST2"] = "ok" if not problems else ", ".join(sorted(set(problems)))

    # ST3
    ratio = _docstring_ratio(pkg_dir) if os.path.isdir(pkg_dir) else 0.0
    scores["ST3"] = 6 if ratio >= 0.5 else 0
    notes["ST3"] = "coverage=%.0f%%" % (ratio * 100)

    dims = {d: 0 for d in DIM_WEIGHTS}
    items = []
    for cid, dim, weight, title in RUBRIC:
        dims[dim] += scores[cid]
        items.append({"id": cid, "dimension": dim, "weight": weight, "score": scores[cid],
                      "title": title, "note": notes[cid]})
    return {"dimensions": dims, "total": sum(dims.values()), "items": items}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--submission", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--verify", required=True)
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    with open(args.verify, encoding="utf-8") as fh:
        report = json.load(fh)
    result = grade(args.submission, args.base, report)
    for item in result["items"]:
        print("%-4s %2d/%-2d %-13s %s  [%s]" % (
            item["id"], item["score"], item["weight"], item["dimension"], item["title"], item["note"]))
    print("dimensions:", result["dimensions"])
    print("TOTAL:", result["total"], "/ 100")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
