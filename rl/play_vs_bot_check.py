"""Acceptance checks for rl/play_vs_bot.py (CPU only).

  .venv/Scripts/python.exe -m rl.play_vs_bot_check http     # (a) + (c): start the server, play a game over HTTP, GET / and /decks
  .venv/Scripts/python.exe -m rl.play_vs_bot_check bot      # (b): the page's bot path against env/remote_worker.js "games"
"""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""

import json
import subprocess
import sys
import time
import urllib.request

from rl.play_vs_bot import DEFAULT_POLICY, Bot, Worker, play_both
from rl.remote import ROOT, RemotePool

PORT = 8799


def call(path, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=300).read()


def check_http():
    srv = subprocess.Popen([sys.executable, "-m", "rl.play_vs_bot", "--port", str(PORT)], cwd=ROOT)
    try:
        for _ in range(120):
            try:
                page = call("/")
                break
            except OSError:
                time.sleep(1)
        print("(c) GET / ->", len(page), "bytes, starts", page[:15], "| has <title>:", b"<title>" in page)
        decks = json.loads(call("/decks"))["decks"]
        print("(c) GET /decks ->", len(decks), "decks, e.g.", [d["name"] for d in decks[:3]], "sizes", {len(d["cards"]) for d in decks})
        t0 = time.time()
        st = json.loads(call("/new", {"humanDeck": decks[7]["name"], "botDeck": "random", "seed": 11, "humanSeat": "random"}))
        n = 0
        while not st["done"]:
            assert st["next"] == "human" and st["options"], st
            st = json.loads(call("/act", {"action": st["options"][0]["i"]}))      # the first legal option each time
            n += 1
        print(f"(a) HTTP game: humanDeck={st['humanDeck']!r} botDeck={st['botDeck']!r} humanSeat={st['humanSeat']} "
              f"winner={st['winner']} ending={st['ending']} error={st['error']} turns={st['turn']} steps={st['steps']} "
              f"human clicks={n} log events={len(st['log'])} {time.time() - t0:.1f}s")
        print("    bot stats:", st["stats"])
        assert st["error"] is None
        ps = (f"$p=Get-Process -Id {srv.pid}; $c=Get-CimInstance Win32_Process -Filter 'ParentProcessId={srv.pid}'|ForEach-Object{{Get-Process -Id $_.ProcessId}}; "
              "'python peak MB: '+[int]($p.PeakWorkingSet64/1MB); $c|ForEach-Object{$_.ProcessName+' peak MB: '+[int]($_.PeakWorkingSet64/1MB)}")
        print(subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout.strip())
    finally:
        srv.terminate()


def check_bot():
    bot, worker = Bot(DEFAULT_POLICY), Worker()
    decks = worker.call({"cmd": "decks"})["decks"]
    names = [d["name"] for d in decks]
    # (deck index a, deck index b, seed): a in seat 1, b in seat 2
    cases = [(0, 1, 101), (7, 16, 102), (3, 20, 103), (12, 5, 104), (21, 9, 105), (23, 2, 106), (10, 10, 107), (14, 18, 108)]
    mine = []
    for a, b, seed in cases:
        mine.append(play_both(worker, bot, names[a], names[b], seed))
    worker.close()
    pool = RemotePool(1)
    msg = {"cmd": "games", "encoding": "tokens", "decks": decks, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
           "history": bot.enc["history"], "chain": bot.enc["chain"], "canon": bot.enc["canon"],
           "jobs": [{"i": a, "j": b, "iSeat": 1, "seed": seed} for a, b, seed in cases]}
    rep = pool.collect([msg], {0: bot.model}, "cpu")[0]
    pool.close()
    by_seed = {r["seed"]: r for r in rep["results"]}
    same = 0
    for (a, b, seed), (w, turns, steps, err) in zip(cases, mine):
        r = by_seed[seed]
        ok = (w, steps, turns) == (r["winner"], r["steps"], r["turns"])
        same += ok
        print(f"seed {seed} decks {a} v {b}: page path winner={w} steps={steps} turns={turns} err={err} | games cmd winner={r['winner']} "
              f"steps={r['steps']} turns={r['turns']} err={r.get('error')} -> {'MATCH' if ok else 'DIFFER'}")
    print(f"(b) {same}/{len(cases)} games identical (winner, steps, turns)")


if __name__ == "__main__":
    {"http": check_http, "bot": check_bot}[sys.argv[1]]()
