"""Grass study, clip set v3: triplets + session plans (+ complete-test rounds).
Same design and parameters as make_grass_triplets.py (plans v1/v2): 600 triplets, composition 1/3 same family /
1/3 mixed / 1/3 other family, no metric values used, 7 rounds over all triplets (panel 1) + 7 rounds over a 120-triplet
panel 2, plans of 40 trials = 34 fresh + 4 mirrored repeats + 2 attention, 30 attention triplets, 3 practice triplets.
Changes against v2: clip set v3 (grass_clips_v3.csv); the cluster that may not repeat inside a triplet is the
recording group (derived/aliased source files of one recording count as one); plan ids carry the prefix G3 so that
they never collide with the registered v1/v2 plan ids; new complete-test rounds G3C1.. (every triplet once, split
into parts of 40 trials, handed to one volunteer in order).
Usage: make_grass_plans_v3.py <grass_clips_v3.csv> <out_dir> [n_complete_rounds]"""
import sys, os, json, hashlib, collections
import numpy as np, pandas as pd
SEED = 20261013; N_TRIPLETS = 600; FRESH = 34; N_REP = 4; N_ATT = 2; ROUNDS = 7; N_PANEL2 = 120; N_ATT_TRIPLETS = 30
clips_csv, out = sys.argv[1:3]; N_COMPLETE = int(sys.argv[3]) if len(sys.argv) > 3 else 5
os.makedirs(out, exist_ok=True); rng = np.random.default_rng(SEED)
C = pd.read_csv(clips_csv); C["fam"] = C.type.str.split("_").str[0]   # grass | shrub
ids = C["clip"].tolist(); src = C.set_index("clip").cluster.to_dict(); fam = C.set_index("clip").fam.to_dict()
use = collections.Counter()
def pick(pool, exclude_src):
    pool = [c for c in pool if src[c] not in exclude_src]
    m = min(use[c] for c in pool); low = [c for c in pool if use[c] == m]; c = low[rng.integers(len(low))]; use[c] += 1; return c
anchors = []
while len(anchors) < N_TRIPLETS: anchors += list(rng.permutation(ids))
anchors = anchors[:N_TRIPLETS]; rows = []
for k, a in enumerate(anchors):
    comp = ["same", "mixed", "other"][k % 3]; same = [c for c in ids if fam[c] == fam[a]]; other = [c for c in ids if fam[c] != fam[a]]
    if comp == "same": b = pick(same, {src[a]}); c = pick(same, {src[a], src[b]})
    elif comp == "mixed": b = pick(same, {src[a]}); c = pick(other, {src[a], src[b]})
    else: b = pick(other, {src[a]}); c = pick(other, {src[a], src[b]})
    rows.append(dict(triplet_id=f"G3_{a}_{k}", study="grass", fold="grass", anchor=a, B=b, C=c, difficulty=comp, note=f"fam={fam[a]}",
                     anchor_scene=src[a], anchor_class=fam[a], B_class=fam[b], C_class=fam[c], panel2=False))
T = pd.DataFrame(rows); idx = T.index.to_numpy().copy(); rng.shuffle(idx); T.loc[idx[:N_PANEL2], "panel2"] = True
att = []
for a in rng.permutation(ids)[:N_ATT_TRIPLETS]:
    c = pick([x for x in ids if fam[x] != fam[a]], {src[a]})
    att.append(dict(triplet_id=f"G3A_{a}", study="attention_grass", fold="grass", anchor=a, B=a, C=c, difficulty="attention", note="B identical to anchor",
                    anchor_scene=src[a], anchor_class=fam[a], B_class=fam[a], C_class=fam[c], panel2=False))
A = pd.DataFrame(att); ALL = pd.concat([T, A], ignore_index=True); ALL.to_csv(os.path.join(out, "triplets_grass_v3.csv"), index=False)
trip = ALL.set_index("triplet_id"); plans = []
def make_round(df, panel, rid, mode="main"):
    tids = df.triplet_id.tolist(); rng.shuffle(tids); chunks = [tids[i:i + FRESH] for i in range(0, len(tids), FRESH)]
    if len(chunks) > 1 and len(chunks[-1]) < FRESH // 2:
        tail = chunks.pop()
        for k, t in enumerate(tail): chunks[k % len(chunks)].append(t)
    for k, ch in enumerate(chunks):
        trials = []
        for tid in ch:
            r = trip.loc[tid]; trials.append(dict(triplet_id=tid, study="grass", anchor=r.anchor, B=r.B, C=r.C, B_side="left" if rng.random() < 0.5 else "right", is_repeat=False, is_attention=False, panel=panel, repeat_of=None))
        for tid in rng.permutation(A.triplet_id.tolist())[:N_ATT]:
            r = trip.loc[tid]; trials.append(dict(triplet_id=tid, study="attention_grass", anchor=r.anchor, B=r.B, C=r.C, B_side="left" if rng.random() < 0.5 else "right", is_repeat=False, is_attention=True, panel=panel, repeat_of=None))
        rng.shuffle(trials)
        cand = [i for i, t in enumerate(trials) if not t["is_attention"] and i < len(trials) * 2 // 3]
        for i in sorted(rng.choice(cand, N_REP, replace=False).tolist()):
            t = dict(trials[i]); t["is_repeat"] = True; t["B_side"] = "right" if t["B_side"] == "left" else "left"
            trials.insert(int(rng.integers(max(i + 8, len(trials) * 2 // 3), len(trials) + 1)), t)
        first = {}
        for i, t in enumerate(trials):
            if not t["is_repeat"]: first.setdefault(t["triplet_id"], i)
        for i, t in enumerate(trials):
            if t["is_repeat"]: t["repeat_of"] = first[t["triplet_id"]]; assert t["repeat_of"] < i
            t["trial_index"] = i
        p = dict(plan_id=f"{rid}_{k:02d}", round=rid, panel=panel, study="grass", n_trials=len(trials), trials=trials)
        if mode != "main": p.update(mode=mode, part=k + 1, n_parts=len(chunks))
        plans.append(p)
for r in range(1, ROUNDS + 1): make_round(T, 1, f"G3R{r}")
for r in range(1, ROUNDS + 1): make_round(T[T.panel2], 2, f"G3P{r}")
for r in range(1, N_COMPLETE + 1): make_round(T, 0, f"G3C{r}", mode="complete")   # complete test: all 600 triplets, parts in order
practice = [dict(triplet_id=r.triplet_id, anchor=r.anchor, B=r.B, C=r.C, B_side="left") for r in T.sample(3, random_state=SEED).itertuples()]
main_plans = [p for p in plans if p.get("mode", "main") == "main"]; comp_plans = [p for p in plans if p.get("mode") == "complete"]
meta = dict(version="v3", seed=SEED, clip_set="grass_clips_v3.csv", n_clips=len(ids), n_clusters=int(C.cluster.nunique()), n_triplets=int(len(T)), n_attention=int(len(A)), n_panel2=N_PANEL2,
            n_plans=len(main_plans), rounds=ROUNDS, trials_per_plan=sorted({p["n_trials"] for p in plans}), composition=T.difficulty.value_counts().to_dict(),
            anchor_use=dict(min=int(pd.Series(anchors).value_counts().min()), max=int(pd.Series(anchors).value_counts().max())),
            candidate_use=dict(min=min(use.values()), max=max(use.values())),
            complete_rounds=N_COMPLETE, complete_parts_per_round=len(comp_plans) // max(N_COMPLETE, 1), n_complete_plans=len(comp_plans))
json.dump(dict(meta=meta, practice=practice, plans=plans), open(os.path.join(out, "plans_grass.json"), "w"), indent=0)
meta["plans_sha256"] = hashlib.sha256(open(os.path.join(out, "plans_grass.json"), "rb").read()).hexdigest()
json.dump(meta, open(os.path.join(out, "plans_grass_meta.json"), "w"), indent=1)
idx_rows = [dict(plan_id=p["plan_id"], round=p["round"], panel=p["panel"], n_trials=p["n_trials"], mode=p.get("mode", "main"), study="grass") for p in plans]
pd.DataFrame(idx_rows).to_csv(os.path.join(out, "plan_index_grass_v3.csv"), index=False)
json.dump(idx_rows, open(os.path.join(out, "plan_index_grass_v3.json"), "w"), indent=0)
print(json.dumps(meta, indent=0))
