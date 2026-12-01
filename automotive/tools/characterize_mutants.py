"""Measure the fault depth of every candidate mutant (decision negation).

For module M and decision k, build M's test driver with -DMUT_<M>=k and run its
vectors in index order; the depth is the first failing index (-1 = equivalent
mutant, never exposed). Depth is a property of the program semantics, so gcc is
used here for speed; the sweep itself builds with the same toolchain as the IAC
experiment.

Output: automotive/data/mutant_depths.csv  (module, decision, depth)

Usage:
    python automotive/tools/characterize_mutants.py
"""

from __future__ import annotations

import csv
import re
import subprocess
import tempfile
from pathlib import Path

AUTO = Path(__file__).resolve().parent.parent


def n_decisions(src: Path) -> int:
    return len(re.findall(r"\bD\(\d+,", src.read_text(encoding="utf-8")))


def main() -> None:
    mods = sorted(p.stem for p in (AUTO / "src").glob("*.c"))
    rows = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        inc = ["-I", str(AUTO / "include")]
        for m in mods:
            subprocess.run(["gcc", "-O0", "-c", *inc, str(AUTO / "src" / f"{m}.c"),
                            "-o", str(td / f"{m}.o")], check=True)
        for m in mods:
            others = [str(td / f"{o}.o") for o in mods if o != m]
            for k in range(n_decisions(AUTO / "src" / f"{m}.c")):
                obj = td / f"mut_{m}.o"
                exe = td / f"t_{m}_{k}.exe"
                subprocess.run(["gcc", "-O0", "-c", *inc, f"-DMUT_{m.upper()}={k}",
                                str(AUTO / "src" / f"{m}.c"), "-o", str(obj)], check=True)
                subprocess.run(["gcc", "-O0", *inc, "-o", str(exe),
                                str(AUTO / "tests" / f"test_{m}.c"), str(obj), *others], check=True)
                depth, idx = -1, 0
                while True:
                    rc = subprocess.run([str(exe), str(idx)], capture_output=True).returncode
                    if rc == 2:
                        break
                    if rc == 1:
                        depth = idx
                        break
                    idx += 1
                rows.append((m + ".c", k, depth))
                print(f"  {m:24} decision {k}: depth {depth}")
    out = AUTO / "data" / "mutant_depths.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["module", "decision", "depth"])
        w.writerows(rows)
    eq = sum(1 for r in rows if r[2] < 0)
    off = sum(1 for r in rows if r[2] >= 0 and r[2] != r[1])
    print(f"Wrote {out}: {len(rows)} candidates, {eq} equivalent, {off} with depth != decision index")


if __name__ == "__main__":
    main()
