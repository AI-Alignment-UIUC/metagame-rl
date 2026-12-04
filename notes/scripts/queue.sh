#!/bin/sh
# The implementation queue's runner (#1296): rows from notes/queue.txt, one at a time, keyed on each chain's own start and
# end lines, never on pids. Each pass: a queued row started and not ended is waited out; else the first row that is
# approved (its notes/plan.csv audit cell starts with "approve"; loop.py does not read that cell), built (runs/<row>/
# record.md and chain.sh), not done and not ended is launched through loop.py (its own checks, retried every minute);
# else it sleeps a minute. Rows can be added to notes/queue.txt while it runs. A chain that dies without its end line holds
# the queue until a human looks. Starts nothing else and plays no game. To stop it, kill it (its pid is in the log entry).
export PATH="/usr/bin:/bin:/mingw64/bin:/c/Windows/System32:$PATH"
cd "$(dirname "$0")/../.." || exit 1
PY=.venv/Scripts/python.exe
launch() {  # $1 label, $2 run id, then loop.py launch options; retried every minute for 3 hours. A run id loop.py already holds
            # (an earlier attempt of the row, set aside) is relaunched once with --resume, loop.py's own way to continue it (#1300)
  L=$1; ID=$2; shift 2
  for i in $(seq 1 180); do
    while [ -f runs/GPU-PAUSE ]; do sleep 60; done
    out=$($PY notes/scripts/loop.py launch $ID "$@" 2>&1); rc=$?
    echo "$out"
    if [ $rc -ne 0 ] && echo "$out" | grep -q "is already registered"; then
      out=$($PY notes/scripts/loop.py launch $ID --resume "$@" 2>&1); rc=$?
      echo "(relaunched with --resume) $out"
    fi
    if [ $rc -eq 0 ]; then echo "$L launched $(date '+%F %T')"; return 0; fi
    sleep 60
  done
  echo "$L NOT launched after 3 hours of tries $(date '+%F %T')"; return 1
}
endafter() {  # wait until file $1 gains a line matching $2 beyond its first $3 lines
  until tail -n +$(($3 + 1)) "$1" 2>/dev/null | grep -q "$2"; do sleep 60; done
  echo "$1: $2 $(date '+%F %T')"
}
state() {  # "running ROW", or "next ROW ID KIND GPU", or "none"
  $PY - <<'EOF' | tr -d '\r'
import csv, pathlib, re
plan = {x["id"]: x for x in csv.DictReader(open("notes/plan.csv", encoding="utf-8"))}
rows = [p for p in (l.split("#")[0].split() for l in open("notes/queue.txt", encoding="utf-8")) if len(p) == 4]
log = lambda r: (pathlib.Path("runs") / r / "launch.log").read_text(encoding="utf-8", errors="ignore") if (pathlib.Path("runs") / r / "launch.log").exists() else ""
for r, *_ in rows:
    s = [m.start() for m in re.finditer(rf"^{r} start", log(r), re.M)]
    e = [m.start() for m in re.finditer(rf"^{r} end", log(r), re.M)]
    if s and (not e or e[-1] < s[-1]):
        print("running", r)
        raise SystemExit
for r, rid, kind, gpu in rows:
    x = plan.get(r)
    if not x or not x["audit"].strip().lower().startswith("approve") or x["status"].strip().lower().startswith("done"):
        continue
    if re.search(rf"^{r} end", log(r), re.M):
        continue
    if (pathlib.Path("runs") / r / "record.md").exists() and (pathlib.Path("runs") / r / "chain.sh").exists():
        print("next", r, rid, kind, gpu)
        raise SystemExit
print("none")
EOF
}
echo "queue start $(date '+%F %T')"
last=""
while :; do
  set -- $(state)
  case "$1" in
    running)
      echo "waiting for $2's end $(date '+%F %T')"
      n=$(grep -n "^$2 start" runs/$2/launch.log | tail -n 1 | cut -d: -f1)
      endafter runs/$2/launch.log "^$2 end" $n; last="" ;;
    next)
      R=$2
      touch runs/$R/launch.log
      n=$(wc -l < runs/$R/launch.log)
      if launch "$R" $3 --candidate $R --record runs/$R/record.md --run runs/$R --kind $4 --gpu-gb $5 -- sh runs/$R/chain.sh; then
        endafter runs/$R/launch.log "^$R end" $n
      fi
      last="" ;;
    *)
      [ "$last" = none ] || echo "nothing ready in notes/queue.txt $(date '+%F %T')"
      last=none
      sleep 60 ;;
  esac
done
