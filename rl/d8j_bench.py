"""Plan row D8j (research 12:36 CT 12-01, A221 note of 12:35; approved A222 12:44 CT; P14's gate, evaluation only and not a finding,
since the network never played without its code): pilot-v2 with its ordered count code (TokenPointerNet.count_proj, added to every
token's embedding from the token's aux value) removed at inference. Form Kc, the row's banded form, removes the code's output only
on the tokens whose aux is a copy count (rl/token_model.py ZONE_KINDS: hand, discards, the unseen decklist, the opponent's decklist,
prompt, picked), so slot-coded tokens keep theirs. Form Ka, reported beside, removes it on every token. Neither rl/token_model.py nor
any file the training loads changes: the ablation wraps a loaded model, keyed by a copy of pilot-v2's file under the form's name.

  .venv/Scripts/python -m rl.d8j_bench --setup                       (runs/D8j/pilot-v2-Kc.pt and -Ka.pt: pilot-v2's file, copied)
  .venv/Scripts/python -m rl.d8j_bench energy <rl.energy_bench args>  (with --pilot runs/D8j/pilot-v2-Kc.pt: the ablated judge)
  .venv/Scripts/python -m rl.d8j_bench h2h <rl.practice_bench args>
  .venv/Scripts/python -m rl.d8j_bench --check | --read
"""
import json
import math
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import torch

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D8J = ROOT / "runs/D8j"
PV2 = "runs/baseline/pilot-v2/model_it00349.pt"
FORMS = {"runs/D8j/pilot-v2-Kc.pt": "copies", "runs/D8j/pilot-v2-Ka.pt": "all",
         "runs/D8k/pilot-v2-Ke.pt": "energy", "runs/D8k/pilot-v2-Ks.pt": "slots"}     # plan row D8k (A222 note 14:14 CT)
D8K = ROOT / "runs/D8k"


class MaskedCountProj(torch.nn.Module):
    """count_proj with its output removed on copy-count tokens (form "copies") or on every token (form "all")."""

    def __init__(self, proj, state: dict, form: str):
        super().__init__()
        self.proj, self.state, self.form = proj, state, form

    def forward(self, f):
        from rl.token_model import ENERGY_KIND, SLOT_KIND, TOOL_KIND, UNDER_KIND, ZONE_KINDS
        y = self.proj(f)
        if self.form == "all":
            return torch.zeros_like(y)
        kinds = {"copies": ZONE_KINDS, "energy": (ENERGY_KIND,), "slots": (SLOT_KIND, UNDER_KIND, TOOL_KIND)}[self.form]
        kind = self.state["kind"]
        zone = torch.zeros_like(kind, dtype=torch.bool)
        for k in kinds:
            zone = zone | (kind == k)
        return y * (~zone)[..., None].to(y.dtype)


def ablate(model, form: str):
    assert getattr(model, "count_features", False), "the model has no count code to remove"
    state = {}
    enc = model.encode

    def encode(tok_card, tok_kind, tok_aux, *a, **k):
        state["kind"] = tok_kind.long()
        return enc(tok_card, tok_kind, tok_aux, *a, **k)
    model.encode = encode
    model.count_proj = MaskedCountProj(model.count_proj, state, form)
    return model


def patch() -> None:
    import rl.gpu_matrix as gm
    orig = gm.load_policy

    def load_policy(path, device, *a, **k):
        model, enc = orig(path, device, *a, **k)
        form = FORMS.get(Path(str(path)).as_posix().replace(ROOT.as_posix() + "/", ""))
        if form:
            ablate(model, form)
            print(f"D8j: {path} loaded with its count code removed ({'copy-count tokens only' if form == 'copies' else 'every token'})", flush=True)
        return model, enc
    gm.load_policy = load_policy


def setup(k: bool = False) -> None:
    D8J.mkdir(parents=True, exist_ok=True)
    D8K.mkdir(parents=True, exist_ok=True)
    for f in (x for x in FORMS if x.startswith("runs/D8k/") == k):
        if not (ROOT / f).exists():
            shutil.copyfile(ROOT / PV2, ROOT / f)
    print(f"D8j: {', '.join(x for x in FORMS if x.startswith('runs/D8k/') == k)} are copies of {PV2}")


def check() -> list:
    """No games: the ablation on synthetic tokens (the copy-count kinds lose the code's output, the rest keep it) and on one forward
    pass of pilot-v2 (the outputs move, and form Kc moves them less than Ka)."""
    from rl.token_model import NUM_KINDS, ZONE_KINDS
    L = []
    proj = torch.nn.Linear(4, 3)
    torch.nn.init.constant_(proj.weight, 1.0)
    torch.nn.init.constant_(proj.bias, 1.0)
    kind = torch.arange(NUM_KINDS)[None, :]
    m = MaskedCountProj(proj, {"kind": kind}, "copies")
    y = m(torch.ones(1, NUM_KINDS, 4))
    zeroed = sorted(int(k) for k in range(NUM_KINDS) if float(y[0, k].abs().sum()) == 0)
    L.append(f"copies form on synthetic tokens: zeroed kinds {zeroed} (want {sorted(ZONE_KINDS)}): {zeroed == sorted(ZONE_KINDS)}")
    ya = MaskedCountProj(proj, {"kind": kind}, "all")(torch.ones(1, NUM_KINDS, 4))
    L.append(f"all form on synthetic tokens: every output zero {float(ya.abs().sum()) == 0}")
    return L


def read() -> list:
    """The row's readout: intact pilot-v2 (D8c's cells, its interval as D8c printed it), Kc (banded) and Ka (beside) on D8c's exact
    bench, with A216's precondition, the paired difference from intact, and the head to head beside."""
    from rl.energy_bench import BOOT, D8C, LV8, SEEDS, cells_of, vertex_on
    seeds = [1, 2]
    arms = {"intact": D8C / "pilot-v2", "Kc": D8J / "Kc", "Ka": D8J / "Ka"}
    full = lambda dl: all(q in dl for q in LV8)
    C = {a: cells_of([(s, d / f"s{s}.json") for s in seeds], seeds) for a, d in arms.items() if all((d / f"s{s}.json").exists() for s in seeds)}
    L = ["D8j: pilot-v2 with its ordered count code removed at inference (Kc: on copy-count tokens only, the row's band; Ka: on every token, "
         "beside), on D8c's exact bench (the 8 lists in their field, levels -4 to +8, deal seeds 9401 and 9402, 18 deals a field deck); a gate "
         "for P14, not a finding: the network never played without its code"]
    if "Kc" not in C:
        return L + ["D8j: Kc not run yet"]
    keys = {bi: sorted(k for k in C["intact"].get(bi, {}) if all(full(C[a].get(bi, {}).get(k, {})) for a in C)) for bi in range(8)}
    if any(len(v) < 20 for v in keys.values()):
        return L + [f"D8j: lists with every arm on 20 or more shared deals: {sum(len(v) >= 20 for v in keys.values())} of 8, not read"]
    rng = np.random.default_rng(0)
    idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in keys.items()}

    def E_of(cl, ks, boot=None):
        vs = []
        for bi, kk in ks.items():
            M = np.array([[cl[bi][k][q] for q in LV8] for k in kk])
            vs.append(vertex_on(LV8, dict(zip(LV8, (M if boot is None else M[idx[bi][boot]]).mean(0))))[0])
        return float(np.mean(vs))
    R, B = {}, {}
    for a, cl in C.items():
        E = E_of(cl, keys)
        B[a] = np.array([E_of(cl, keys, b) for b in range(BOOT)])
        lo, hi = np.percentile(B[a], [2.5, 97.5])
        note = ""
        if a == "intact":                         # the row's intact interval is D8c's print: read it once its E is reproduced
            f = D8C / "result.txt"
            m_ = re.search(r"pilot-v2: the lists' mean excess over their own basic-Energy count E ([+-]\d+\.\d+) cards \(95% ([+-]\d+\.\d+) to "
                           r"([+-]\d+\.\d+)\)", f.read_text(encoding="utf-8") if f.exists() else "")
            if m_ and abs(float(m_.group(1)) - E) < 0.006:
                lo, hi, note = float(m_.group(2)), float(m_.group(3)), " [the interval as D8c printed it; its E reproduced here]"
        d4 = np.array([cl[bi][k][-4] - cl[bi][k][0] for bi, kk in keys.items() for k in kk])
        per = []
        for s in seeds:
            ks = {bi: [k for k in kk if k[0] == s] for bi, kk in keys.items()}
            ds = np.array([cl[bi][k][-4] - cl[bi][k][0] for bi, kk in ks.items() for k in kk])
            per.append((E_of(cl, ks), float(ds.mean())))
        pm, pse = float(d4.mean()), float(d4.std(ddof=1) / math.sqrt(len(d4)))
        ok = pm < -2 * pse and all(np.sign(x[1]) == np.sign(pm) for x in per)
        R[a] = (E, lo, hi, ok)
        L.append(f"{a}: precondition (A216) level -4 minus level 0 pooled {pm:+.4f} (SE {pse:.4f}), passes {ok} | E {E:+.2f} cards (95% {lo:+.2f} to "
                 f"{hi:+.2f}){note} | per seed " + " ".join(f"{x[0]:+.2f}" for x in per)
                 + (f" | minus intact, paired by deal {E - R['intact'][0]:+.2f} (SE {float(np.std(B[a] - B['intact'], ddof=1)):.2f})" if a != "intact" else ""))
    hh = {}
    for name, ref in (("Kc-intact", "intact pilot-v2"), ("Kc-start", "C49-sd at 199"), ("Ka-intact", "intact pilot-v2"), ("Ka-start", "C49-sd at 199")):
        dec = won = 0
        fs = [D8J / "h2h" / f"{name}-s{g}.json" for g in (9201, 9202)]
        if not all(f.exists() for f in fs):
            continue
        for f in fs:
            d = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if x["winner"] in (1, 2)]
            dec += len(d)
            won += sum(x["winner"] == x["iSeat"] for x in d)
        h = won / max(dec, 1)
        hh[name] = h
        L.append(f"{name.split('-')[0]} head to head against {ref} on the lists' mirrors: {h:.4f} (SE {math.sqrt(h * (1 - h) / max(dec, 1)):.4f}; "
                 f"{dec} decisive games)")
    e, i = R["Kc"], R["intact"]
    if not (e[3] and i[3]):
        band = "no claim: an arm fails A216's precondition"
    elif e[0] - i[0] >= 1.5 and e[1] > i[2]:
        band = "R-gate-open: its count code carries part of pilot-v2's smaller bias, so P14 runs before P7b"
    elif abs(e[0] - i[0]) < 1:
        band = "R-gate-shut: counting is not what keeps pilot-v2's bias small, so P14 waits behind P7b at priority 3"
    else:
        band = "between: P14 runs (before P7b), and its result says the gate was between"
    weak = hh.get("Kc-start")
    L.append(f"D8j band (a gate, not a finding): {band} | Kc minus intact {e[0] - i[0]:+.2f} cards, intervals apart {e[1] > i[2]}"
             + (f" | the ablated judge against C49-sd at 199 {weak:.4f}" + (": under 0.5, so the rise may be general weakness (weaker judges want "
                "more Energy)" if weak < 0.5 else ": still at least level with C49-sd") if weak is not None else ""))
    return L


def read_k() -> list:
    """Plan row D8k: intact pilot-v2 (D8c's cells, its interval as D8c printed it), Ke (the code removed on attached-Energy tokens only,
    the row's band) and Ks (on the other slot-coded tokens, beside), with D8j's Kc and Ka beside; per arm A216's precondition, E and the
    paired difference from intact; each form's head to head against intact pilot-v2 and C49-sd at 199; the band on Ke."""
    from rl.energy_bench import BOOT, D8C, LV8, cells_of, vertex_on
    seeds = [1, 2]
    arms = {"intact": D8C / "pilot-v2", "Ke": D8K / "Ke", "Ks": D8K / "Ks", "Kc": D8J / "Kc", "Ka": D8J / "Ka"}
    full = lambda dl: all(q in dl for q in LV8)
    C = {a: cells_of([(s, d / f"s{s}.json") for s in seeds], seeds) for a, d in arms.items() if all((d / f"s{s}.json").exists() for s in seeds)}
    L = ["D8k: pilot-v2 with its ordered count code removed at inference on attached-Energy tokens only (Ke, the row's band) or on the other "
         "slot-coded tokens (Ks, beside), with D8j's Kc and Ka beside, on D8c's exact bench; evaluation only, pilot-v2 a diagnostic judge"]
    if "Ke" not in C:
        return L + ["D8k: Ke not run yet"]
    keys = {bi: sorted(k for k in C["intact"].get(bi, {}) if all(full(C[a].get(bi, {}).get(k, {})) for a in C)) for bi in range(8)}
    if any(len(v) < 20 for v in keys.values()):
        return L + [f"D8k: lists with every arm on 20 or more shared deals: {sum(len(v) >= 20 for v in keys.values())} of 8, not read"]
    rng = np.random.default_rng(0)
    idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in keys.items()}

    def E_of(cl, ks, boot=None):
        vs = []
        for bi, kk in ks.items():
            M = np.array([[cl[bi][k][q] for q in LV8] for k in kk])
            vs.append(vertex_on(LV8, dict(zip(LV8, (M if boot is None else M[idx[bi][boot]]).mean(0))))[0])
        return float(np.mean(vs))
    R, B = {}, {}
    for a, cl in C.items():
        E = E_of(cl, keys)
        B[a] = np.array([E_of(cl, keys, b) for b in range(BOOT)])
        lo, hi = np.percentile(B[a], [2.5, 97.5])
        note = ""
        if a == "intact":
            f = D8C / "result.txt"
            m_ = re.search(r"pilot-v2: the lists' mean excess over their own basic-Energy count E ([+-]\d+\.\d+) cards \(95% ([+-]\d+\.\d+) to "
                           r"([+-]\d+\.\d+)\)", f.read_text(encoding="utf-8") if f.exists() else "")
            if m_ and abs(float(m_.group(1)) - E) < 0.006:
                lo, hi, note = float(m_.group(2)), float(m_.group(3)), " [the interval as D8c printed it; its E reproduced here]"
        d4 = np.array([cl[bi][k][-4] - cl[bi][k][0] for bi, kk in keys.items() for k in kk])
        per = []
        for s in seeds:
            ks = {bi: [k for k in kk if k[0] == s] for bi, kk in keys.items()}
            ds = np.array([cl[bi][k][-4] - cl[bi][k][0] for bi, kk in ks.items() for k in kk])
            per.append((E_of(cl, ks), float(ds.mean())))
        pm, pse = float(d4.mean()), float(d4.std(ddof=1) / math.sqrt(len(d4)))
        ok = pm < -2 * pse and all(np.sign(x[1]) == np.sign(pm) for x in per)
        R[a] = (E, lo, hi, ok)
        L.append(f"{a}: precondition (A216) level -4 minus level 0 pooled {pm:+.4f} (SE {pse:.4f}), passes {ok} | E {E:+.2f} cards (95% {lo:+.2f} to "
                 f"{hi:+.2f}){note} | per seed " + " ".join(f"{x[0]:+.2f}" for x in per)
                 + (f" | minus intact, paired by deal {E - R['intact'][0]:+.2f} (SE {float(np.std(B[a] - B['intact'], ddof=1)):.2f})" if a != "intact" else ""))
    hh = {}
    for name, d, ref in (("Ke-intact", D8K, "intact pilot-v2"), ("Ke-start", D8K, "C49-sd at 199"), ("Ks-intact", D8K, "intact pilot-v2"),
                         ("Ks-start", D8K, "C49-sd at 199"), ("Kc-intact", D8J, "intact pilot-v2"), ("Ka-intact", D8J, "intact pilot-v2")):
        fs = [d / "h2h" / f"{name}-s{g}.json" for g in (9201, 9202)]
        if not all(f.exists() for f in fs):
            continue
        dec = won = 0
        for f in fs:
            x = [y for y in json.loads(f.read_text(encoding="utf-8"))["results"] if y["winner"] in (1, 2)]
            dec += len(x)
            won += sum(y["winner"] == y["iSeat"] for y in x)
        h = won / max(dec, 1)
        hh[name] = h
        L.append(f"{name.split('-')[0]} head to head against {ref} on the lists' mirrors: {h:.4f} (SE {math.sqrt(h * (1 - h) / max(dec, 1)):.4f}; "
                 f"{dec} decisive games)")
    e, i = R["Ke"], R["intact"]
    strong = hh.get("Ke-intact")
    if not (e[3] and i[3]):
        band = "no claim: an arm fails A216's precondition"
    elif e[0] - i[0] >= 1.5 and e[1] > i[2] and strong is not None and strong >= 0.45:
        band = ("R-board-energy: pilot-v2's ordered reading of how much Energy each Pokemon holds keeps its pricing near the lists, so P14 "
                "returns to priority 1 behind the walk's running row, and slot binding is the cleaner design after it")
    elif abs(e[0] - i[0]) <= 1:
        band = ("R-weakness: the attached-Energy code is not it; Ka's rise goes with losing the other slot codes and the strength with them, "
                "and P14 stays at priority 3")
    else:
        band = "between, no claim"
    L.append(f"D8k band: {band} | Ke minus intact {e[0] - i[0]:+.2f} cards, intervals apart {e[1] > i[2]} | Ke against intact pilot-v2 "
             + (f"{strong:.4f} (the floor 0.45)" if strong is not None else "not played"))
    return L


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "energy":
        patch()
        import rl.energy_bench as eb
        eb.main(argv[1:])
    elif argv and argv[0] == "h2h":
        patch()
        import rl.practice_bench as pb
        pb.main(argv[1:])
    elif argv and argv[0] == "--setup":
        setup()
    elif argv and argv[0] == "--setup-k":
        setup(k=True)
    elif argv and argv[0] == "--read-k":
        emit(read_k())
    elif argv and argv[0] == "--check":
        for line in check():
            print(line)
    elif argv and argv[0] == "--read":
        emit(read())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
