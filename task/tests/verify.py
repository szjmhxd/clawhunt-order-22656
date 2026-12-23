"""Acceptance verifier for the lumen Performance Optimization task.

Usage:
    python verify.py --workspace <path-to-workspace> [--json <report.json>]

Groups:
  correctness - semantics must be preserved (C1-C6): pass on initial and fixed
  performance - speed must improve >= 3x vs the frozen baseline (P1-P2):
                fail on initial, pass on optimized submissions
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

CHECK_WORKER = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
payload = json.loads(sys.stdin.read())
try:
    from lumen import execute
    from lumen.errors import LumenError
except Exception as exc:
    print(json.dumps({"ok": False, "error": type(exc).__name__, "is_lumen": False,
                      "msg": str(exc)[:200]}))
    sys.exit(0)
try:
    out = execute(payload["source"])
    print(json.dumps({"ok": True, "out": out}))
except Exception as exc:
    print(json.dumps({"ok": False, "error": type(exc).__name__,
                      "is_lumen": isinstance(exc, LumenError), "msg": str(exc)[:200]}))
'''

PERF_WORKER = r'''
import json, sys, time
sys.path.insert(0, sys.argv[1])
from lumen import execute
src = sys.stdin.read()
started = time.perf_counter()
out = execute(src)
elapsed = time.perf_counter() - started
print(json.dumps({"out": out, "sec": elapsed}))
'''

B1 = """let i = 0
let s = 0
repeat 800 {
  let j = 0
  repeat 500 {
    set s = s + (i * 3 + j) % 7
    set j = j + 1
  }
  set i = i + 1
}
print s
"""

B2 = B1.replace("repeat 800 {", "repeat 3000 {")


class Verifier:
    """Runs correctness and performance checks against a workspace."""

    def __init__(self, ws):
        self.ws = os.path.abspath(ws)
        self.baseline = os.path.join(os.path.dirname(os.path.abspath(__file__)), "baseline")
        self.checks = []
        self._baseline_cache = {}

    def record(self, cid, group, ok, detail=""):
        self.checks.append({"id": cid, "group": group, "ok": bool(ok), "detail": detail})

    def _check(self, source, timeout=30):
        try:
            p = subprocess.run(
                [sys.executable, "-c", CHECK_WORKER, self.ws],
                input=json.dumps({"source": source}),
                capture_output=True, text=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "Timeout", "is_lumen": False, "msg": "timeout"}
        lines = [ln for ln in p.stdout.splitlines() if ln.strip().startswith("{")]
        if not lines:
            return {"ok": False, "error": "NoWorkerOutput", "is_lumen": False,
                    "msg": (p.stderr or "")[-200:]}
        try:
            return json.loads(lines[-1])
        except ValueError:
            return {"ok": False, "error": "BadWorkerOutput", "is_lumen": False, "msg": lines[-1][:200]}

    def _perf(self, root, source, timeout=120):
        try:
            p = subprocess.run(
                [sys.executable, "-c", PERF_WORKER, os.path.abspath(root)],
                input=source, capture_output=True, text=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {"error": "Timeout", "out": None, "sec": float("inf")}
        lines = [ln for ln in p.stdout.splitlines() if ln.strip().startswith("{")]
        if not lines:
            return {"error": "NoWorkerOutput", "out": None, "sec": float("inf"),
                    "msg": (p.stderr or "")[-200:]}
        try:
            return json.loads(lines[-1])
        except ValueError:
            return {"error": "BadWorkerOutput", "out": None, "sec": float("inf")}

    def _baseline_time(self, name, source):
        if name not in self._baseline_cache:
            self._baseline_cache[name] = self._perf(self.baseline, source, timeout=180)
        return self._baseline_cache[name]

    def _correctness(self):
        # C1 arithmetic and precedence
        src = ("print 2 + 3 * 4 - 5\nprint (2 + 3) * 4\nprint -7 / 2\nprint 7 % 3\n"
               "print -2 ** 2\nprint 2 ** 3 ** 2\nprint - -5\n")
        expected = [9, 20, -4, 1, -4, 512, 5]
        res = self._check(src)
        self.record("C1-arithmetic", "correctness", res.get("ok") and res.get("out") == expected,
                    "out=%r expected=%r err=%s" % (res.get("out"), expected, res.get("error", "")))

        # C2 variables and typed errors
        res = self._check("let a = 3\nset a = a * 4\nprint a")
        err1 = self._check("print nope")
        err2 = self._check("set z = 1")
        ok = (res.get("ok") and res.get("out") == [12]
              and err1.get("is_lumen") is True and err2.get("is_lumen") is True)
        self.record("C2-variables", "correctness", ok,
                    "out=%r errs=%s/%s" % (res.get("out"), err1.get("error"), err2.get("error")))

        # C3 loops and branches
        src = ("let total = 0\nrepeat 3 {\n  if 1 {\n    repeat 2 { set total = total + 1 }\n"
               "  } else { set total = total + 100 }\n}\nprint total\n"
               "if 0 { print 1 } else { print 2 }\n")
        res = self._check(src)
        self.record("C3-loops-branches", "correctness", res.get("ok") and res.get("out") == [6, 2],
                    "out=%r err=%s" % (res.get("out"), res.get("error", "")))

        # C4 short-circuit logic
        src = "print 0 && (1 / 0)\nprint 1 || (1 / 0)\nprint 5 && 0\nprint 0 || 7\nprint !0\nprint !9\n"
        res = self._check(src)
        self.record("C4-short-circuit", "correctness", res.get("ok") and res.get("out") == [0, 1, 0, 1, 1, 0],
                    "out=%r err=%s" % (res.get("out"), res.get("error", "")))

        # C5 error types
        bad_sources = ["print 1 +", "print 1 / 0", "print 2 ** -1",
                       "repeat -1 { print 1 }", "set q = 5"]
        details = []
        all_ok = True
        for s in bad_sources:
            res = self._check(s)
            ok = res.get("ok") is False and res.get("is_lumen") is True
            all_ok = all_ok and ok
            details.append("%s:%s" % (res.get("error"), res.get("is_lumen")))
        self.record("C5-error-types", "correctness", all_ok, "; ".join(details))

        # C6 CLI behaviour
        with tempfile.TemporaryDirectory() as tmp:
            good = os.path.join(tmp, "good.lum")
            bad = os.path.join(tmp, "bad.lum")
            with open(good, "w", encoding="utf-8") as fh:
                fh.write("print 1 + 2\nprint 4 * 5\n")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write("print (\n")
            env = dict(os.environ)
            env["PYTHONPATH"] = self.ws + os.pathsep + env.get("PYTHONPATH", "")
            try:
                p1 = subprocess.run([sys.executable, "-m", "lumen", "run", good],
                                    cwd=tmp, env=env, capture_output=True, text=True, timeout=30)
                p2 = subprocess.run([sys.executable, "-m", "lumen", "run", bad],
                                    cwd=tmp, env=env, capture_output=True, text=True, timeout=30)
                ok = (p1.returncode == 0 and p1.stdout.split() == ["3", "20"]
                      and p2.returncode != 0 and "lumen: error" in (p2.stderr or ""))
                detail = "rc=%s/%s out=%r" % (p1.returncode, p2.returncode, p1.stdout.strip())
            except subprocess.TimeoutExpired:
                ok, detail = False, "timeout"
            self.record("C6-cli", "correctness", ok, detail)

    def _performance(self):
        for cid, name, source in (("P1-medium", "b1", B1), ("P2-large", "b2", B2)):
            base = self._baseline_time(name, source)
            cand = self._perf(self.ws, source, timeout=120)
            base_out, base_sec = base.get("out"), base.get("sec", float("inf"))
            cand_out, cand_sec = cand.get("out"), cand.get("sec", float("inf"))
            speedup = (base_sec / cand_sec) if cand_sec and cand_sec > 0 else 0.0
            ok = (cand.get("error") is None and base_out is not None and cand_out == base_out
                  and speedup >= 3.0)
            self.record(cid, "performance", ok,
                        "out_ok=%s base=%.3fs cand=%.3fs speedup=%.2fx err=%s" % (
                            cand_out == base_out, base_sec, cand_sec, speedup, cand.get("error", "")))

    def run(self):
        self._correctness()
        self._performance()
        return self.checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    checks = Verifier(args.workspace).run()
    passed = sum(1 for c in checks if c["ok"])
    for c in checks:
        print("%s %s  %s" % ("PASS" if c["ok"] else "FAIL", c["id"], c["detail"]))
    print("summary: %d/%d passed" % (passed, len(checks)))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"workspace": os.path.abspath(args.workspace), "checks": checks,
                       "passed": passed, "total": len(checks), "all_ok": passed == len(checks)},
                      fh, ensure_ascii=False, indent=2)
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
