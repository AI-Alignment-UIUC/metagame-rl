"""Play a full game against the trained bot in the browser (127.0.0.1 only).

Run:  .venv/Scripts/python.exe -m rl.play_vs_bot [--policy runs/P12/A/checkpoint.pt] [--port 8765]
then open http://127.0.0.1:8765/

The game runs in env/tools/play_worker.js (one human seat, one bot seat). The bot is the pilot checkpoint on the CPU,
greedy (argmax), asked one decision at a time through the same steps rl/remote.py takes for a greedy model seat:
trim_inputs, the masked log-softmax, argmax. Endpoints: GET /, GET /decks, POST /new, GET /state, POST /act.
The pilot is read only; the GPU is never used (the training runs hold it).
"""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""             # the GPU is the training runs'

import argparse
import json
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import torch

from rl.gpu_matrix import load_policy
from rl.remote import ROOT, enc_of, trim_inputs

DEFAULT_POLICY = "runs/P12/A/checkpoint.pt"
TOKEN_FIELDS = (("tok_card", "tokCard", np.int16), ("tok_kind", "tokKind", np.uint8), ("tok_aux", "tokAux", np.uint8),
                ("glob", "glob", np.uint8), ("slots", "slots", np.uint8), ("cand", "cand", np.int16))


class Bot:
    """The pilot on the CPU: one greedy decision at a time."""

    def __init__(self, policy: str = DEFAULT_POLICY, threads: int = 4):
        torch.set_num_threads(min(threads, 4))
        self.model, self.encoding = load_policy(policy, "cpu")
        assert self.encoding == "tokens", "this page plays token pilots"
        self.enc = enc_of(self.model)               # { canon, chain, history }: sent to the worker's encoder
        self.times = []

    @torch.no_grad()
    def decide(self, obs: dict, legal: list, topk: int = 3):
        """-> (action, value, top): the argmax legal option, the value estimate, the top options as [(id, probability)]."""
        t0 = time.perf_counter()
        inputs = [torch.from_numpy(np.array(obs[js], dtype=dt)).view(1, -1) for _, js, dt in TOKEN_FIELDS]
        inputs.append(torch.tensor([obs["nCand"]], dtype=torch.int32))
        inputs = trim_inputs(inputs, self.model)
        logits, value = self.model(*inputs)
        if value.dim() == 2:                        # an outcome head: the mover's own points first
            value = value[:, 0]
        mask = torch.zeros(logits.shape, dtype=torch.bool)
        mask[0, torch.tensor(legal, dtype=torch.long)] = True
        logp = torch.log_softmax(logits.float().masked_fill(~mask, -1e9), -1)
        action = int(logp.argmax(-1))
        tv, ti = logp.topk(min(topk, len(legal)), -1)
        top = [(int(i), float(v.exp())) for v, i in zip(tv[0], ti[0])]
        self.times.append(time.perf_counter() - t0)
        return action, float(value[0]), top


class Worker:
    """env/tools/play_worker.js as a subprocess, one JSON line each way."""

    def __init__(self):
        self.p = subprocess.Popen(["node", str(ROOT / "env/tools/play_worker.js")], cwd=ROOT, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1)

    def call(self, msg: dict) -> dict:
        self.p.stdin.write(json.dumps(msg) + "\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("play_worker.js exited")
        r = json.loads(line)
        if not r.get("ok"):
            raise RuntimeError("play_worker.js: " + str(r.get("error")))
        return r

    def close(self):
        try:
            self.p.stdin.write('{"cmd":"quit"}\n')
            self.p.stdin.flush()
        except OSError:
            pass


def bot_turn(worker: Worker, bot: Bot, st: dict, log: list) -> dict:
    """Plays the bot's decisions until the human must decide or the game ends. Each decision's event gets the bot's top
    options (key, label, probability) and the value estimate. Every event of the game goes to `log`."""
    log.extend(st["events"])
    while st["next"] == "bot":
        action, value, top = bot.decide(st["obs"], st["legal"])
        opts = st["options"]
        info = {"top": [{"key": opts[i]["key"], "label": opts[i]["label"], "p": round(p, 4)} for i, p in top],
                "value": round(value, 4), "ms": round(bot.times[-1] * 1000, 1), "options": len(opts)}
        st = worker.call({"cmd": "step", "action": action})
        st["events"][0].update(info)
        log.extend(st["events"])
    return st


def play_both(worker: Worker, bot: Bot, deck_a, deck_b, seed: int):
    """A whole game with the bot in both seats (deck_a seat 1, deck_b seat 2) through the page's bot path:
    -> (winner, turns, steps). For the check against env/remote_worker.js's "games" command."""
    st = worker.call({"cmd": "new", "humanDeck": deck_a, "botDeck": deck_b, "seed": seed, "humanSeat": 0, **bot.enc})
    log = []
    st = bot_turn(worker, bot, st, log)
    assert st["done"], st
    return st["winner"], st["turn"], st["steps"], st["error"]


class Session:
    """The one game the page shows, and the pilot and worker it uses."""

    def __init__(self, bot: Bot, worker: Worker):
        self.bot, self.worker = bot, worker
        self.lock = threading.Lock()
        self.st = None
        self.log = []
        self.game = 0
        self.meta = {}

    def decks(self):
        return self.worker.call({"cmd": "decks"})["decks"]

    def new(self, body: dict):
        import random
        pool = [d["name"] for d in self.decks()]
        human = body.get("humanDeck")
        if human not in pool:
            raise ValueError("humanDeck must be a pool deck name")
        bot_deck = body.get("botDeck") or "random"
        seed = body.get("seed")
        seed = random.randrange(1, 2 ** 31) if seed is None else int(seed)
        if bot_deck == "random":
            bot_deck = random.Random(seed).choice(pool)
        elif bot_deck not in pool:
            raise ValueError("botDeck must be 'random' or a pool deck name")
        seat = body.get("humanSeat", "random")
        self.log = []
        self.game += 1
        st = self.worker.call({"cmd": "new", "humanDeck": human, "botDeck": bot_deck, "seed": seed, "humanSeat": seat, **self.bot.enc})
        self.meta = {"humanDeck": human, "botDeck": bot_deck, "seed": seed}
        self.st = bot_turn(self.worker, self.bot, st, self.log)
        return self.state()

    def act(self, action: int):
        if self.st is None:
            raise ValueError("no game: POST /new first")
        if self.st["done"] or self.st["next"] != "human":
            raise ValueError("it is not the human's decision")
        st = self.worker.call({"cmd": "step", "action": int(action)})
        self.st = bot_turn(self.worker, self.bot, st, self.log)
        return self.state()

    def state(self):
        if self.st is None:
            return {"game": 0}
        s = self.st
        ts = self.bot.times
        out = {k: s[k] for k in ("done", "winner", "ending", "error", "turn", "steps", "next", "humanSeat", "view", "prompt", "deckNames")}
        out.update(game=self.game, options=s["options"] if s["next"] == "human" else [], log=self.log, **self.meta,
                   stats={"bot_decisions": len(ts), "mean_ms": round(1000 * sum(ts) / len(ts), 1) if ts else 0,
                          "max_ms": round(1000 * max(ts), 1) if ts else 0})
        return out


def card_texts() -> dict:
    """Each card's printed text as the engine implements it (notes/data/cards/pool.json, generated from the engine), keyed
    by fullName: Pokemon get stage, type, HP, Powers, attacks (cost letters, damage, text), Weakness, Resistance and
    Retreat; Trainers and Energy get their rules text."""
    pool = json.loads((Path(__file__).resolve().parent.parent / "notes/data/cards/pool.json").read_text(encoding="utf-8"))
    letters = "CGFPWLMDRNY"                                          # pool["types"] order: COLORLESS, GRASS, ...
    names = [t.capitalize() for t in pool["types"]]
    cost = lambda v: "".join(letters[i] * n for i, n in enumerate(v)) or "0"
    kinds = lambda v: ", ".join(names[i] for i, n in enumerate(v) if n) or "none"
    out = {}
    for c in pool["cards"]:
        if c["superType"] == 1:                                      # Pokemon
            out[c["fullName"]] = {
                "kind": "pokemon", "hp": c["hp"], "type": kinds(c["types"]), "evolvesFrom": c["evolvesFrom"],
                "powers": [{"name": p["name"], "text": p["text"]} for p in c["powers"]],
                "attacks": [{"name": a["name"], "cost": cost(a["cost"]), "damage": a.get("damageText") or "", "text": a["text"]}
                            for a in c["attacks"]],
                "weakness": kinds(c["weakness"]), "resistance": kinds(c["resistance"]), "retreat": c["retreat"]}
        else:                                                        # Trainer (2) or Energy (3): text after "Name. Kind. "
            d = c["description"]
            d = d[len(c["name"]) + 2:] if d.startswith(c["name"] + ". ") else d      # names may hold ". " (Mr. Fuji)
            out[c["fullName"]] = {"kind": "trainer" if c["superType"] == 2 else "energy",
                                  "text": d.split(". ", 1)[1] if ". " in d else d}
    return out


CARDS = card_texts()


def make_handler(sess: Session, page: Path):
    class H(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _run(self, fn):
            try:
                with sess.lock:
                    self._send(200, fn())
            except (ValueError, KeyError) as e:
                self._send(400, {"error": str(e)})
            except Exception as e:                     # the worker died, the engine broke: show it on the page
                self._send(500, {"error": f"{type(e).__name__}: {e}"})

        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                self._send(200, page.read_bytes(), "text/html; charset=utf-8")
            elif path == "/decks":
                self._run(lambda: {"decks": sess.decks()})
            elif path == "/state":
                self._run(sess.state)
            elif path == "/cards":
                self._send(200, CARDS)
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return self._send(400, {"error": "bad JSON"})
            path = self.path.split("?")[0]
            if path == "/new":
                self._run(lambda: sess.new(body))
            elif path == "/act":
                self._run(lambda: sess.act(body["action"]))
            else:
                self._send(404, {"error": "not found"})

        def log_message(self, *a):
            pass

    return H


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", default=DEFAULT_POLICY)
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args(argv)
    bot = Bot(args.policy)
    worker = Worker()
    sess = Session(bot, worker)
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(sess, Path(__file__).with_name("play_vs_bot.html")))
    print(f"pilot {args.policy} on the CPU; open http://127.0.0.1:{args.port}/", flush=True)
    try:
        srv.serve_forever()
    finally:
        worker.close()


if __name__ == "__main__":
    main()
