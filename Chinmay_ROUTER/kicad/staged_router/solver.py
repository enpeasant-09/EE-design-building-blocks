"""The slot for a field solver. SimBench goes here once its command line is confirmed. Until then Elmer can be used.

Settings: solver.json next to this file, for example
  {"solver": "elmer", "elmer": "C:/Program Files/Elmer/bin/ElmerSolver.exe"}
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, "solver.json")


def settings():
    if os.path.exists(SETTINGS):
        with open(SETTINGS, encoding="utf-8") as f:
            return json.load(f)
    return {}


def state():
    s = settings()
    kind = s.get("solver")
    if not kind:
        return {"ready": False, "name": "", "text": "No field solver is set up. The built-in solvers do the checks. To add one, see the README."}
    name = {"elmer": "Elmer", "simbench": "SimBench"}.get(kind, kind)
    path = s.get(kind, "")
    if not path or not os.path.exists(path):
        return {"ready": False, "name": name, "text": "%s is chosen, but it is not at the path in solver.json." % name}
    return {"ready": True, "name": name, "text": "%s checks the built-in solvers on the routed board." % name}


def python(s):
    """Inside KiCad sys.executable can be KiCad itself. Its own Python is in the same folder."""
    if s.get("python"):
        return s["python"]
    d, n = os.path.split(sys.executable)
    if n.lower().startswith("python"):
        return sys.executable
    for q in ("python.exe", "python3", "python"):
        if os.path.exists(os.path.join(d, q)):
            return os.path.join(d, q)
    return "python3" if os.name != "nt" else "python"


def run(case):
    s, st = settings(), state()
    if not st["ready"]:
        raise RuntimeError(st["text"])
    with tempfile.TemporaryDirectory(prefix="staged_router_") as d:
        c, o = os.path.join(d, "case.json"), os.path.join(d, "result.json")
        with open(c, "w", encoding="utf-8") as f:
            json.dump(case, f)
        p = subprocess.run([python(s), os.path.join(HERE, "bridge.py"), c, "-o", o, "--solver", s["solver"], "--path", s[s["solver"]]],
                           capture_output=True, text=True, timeout=s.get("timeout", 1800),
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if p.returncode:
            raise RuntimeError((p.stderr.strip().splitlines() or ["the solver stopped"])[-1])
        with open(o, encoding="utf-8") as f:
            return json.load(f)
