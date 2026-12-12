"""Loop bookkeeping for state/STATE.json and state/loops.csv. Functions only.

  python3 scripts/state.py guard  --loop N         -> exit 0 go, 10 budget spent, 11 lock busy
  python3 scripts/state.py log    --loop N --phase P0 --objective "..." --decision KEEP|REVERT
                                  [--next "..."]    reads state/previews/latest/metrics.json
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "state", "STATE.json")
LOOPS = os.path.join(ROOT, "state", "loops.csv")
FIELDS = ["loop", "phase", "objective", "score", "gates", "decision", "glb_mb", "draw_calls", "tris", "build_s", "notes"]
LOCK_MINUTES = 55


def now():
    return dt.datetime.now(dt.timezone.utc)


def read_state():
    with open(STATE, encoding="utf-8") as f:
        return json.load(f)


def write_state(state):
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
        f.write("\n")


def guard(state):
    if state["loop"] > state.get("loop_budget", 50):
        return 10, state, "DONE — budget spent"
    lock = state.get("lock") or {}
    if lock.get("held"):
        age = (now() - dt.datetime.fromisoformat(lock["started_at"].replace("Z", "+00:00"))).total_seconds() / 60
        if age < LOCK_MINUTES:
            return 11, state, f"lock held {age:.0f} min by loop {lock.get('loop')}; exiting"
        state.setdefault("crashed", []).append({"loop": lock.get("loop"), "lock_started": lock["started_at"]})
    state["lock"] = {"held": True, "started_at": now().strftime("%Y-%m-%dT%H:%M:%SZ"), "loop": state["loop"]}
    return 0, state, f"lock set for loop {state['loop']}"


def log_loop(state, args):
    m = json.load(open(os.path.join(ROOT, "state", "previews", "latest", "metrics.json"), encoding="utf-8"))
    gates = "".join(k for k, v in m["gates"].items() if v) if m["gates_pass"] else "FAIL:" + ",".join(k for k, v in m["gates"].items() if not v)
    row = {"loop": args.loop, "phase": args.phase, "objective": args.objective, "score": m["score"], "gates": gates,
           "decision": args.decision, "glb_mb": m["web"]["glb_mb"], "draw_calls": m["web"]["draw_calls"],
           "tris": m["web"]["tris"], "build_s": m.get("build_s"), "notes": args.notes}
    new = not os.path.exists(LOOPS)
    with open(LOOPS, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
    if args.decision == "KEEP":
        state["last_kept"] = {"loop": args.loop, "score": m["score"]}
        if m["score"] > state["best"]["score"]:
            state["best"] = {"loop": args.loop, "score": m["score"]}
    state["loop"] = args.loop + 1
    state["next_hint"] = args.next
    state["lock"] = {"held": False, "started_at": None, "loop": None}
    return state


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["guard", "log"])
    ap.add_argument("--loop", type=int, required=True)
    ap.add_argument("--phase", default="")
    ap.add_argument("--objective", default="")
    ap.add_argument("--decision", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--next", default="")
    args = ap.parse_args()
    state = read_state()
    if args.cmd == "guard":
        code, state, msg = guard(state)
        if code == 0:
            write_state(state)
        print(msg)
        return code
    write_state(log_loop(state, args))
    print("logged loop", args.loop)
    return 0


if __name__ == "__main__":
    sys.exit(main())
