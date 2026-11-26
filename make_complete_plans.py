"""Complete-test plans for the mixed-scenes study: every eligible main + S-dyn triplet once per round, split into parts.
Same eligibility, plan structure and repeat/attention rules as make_plans.py (51 fresh + 6 mirrored repeats + 3 attention
= 60 trials per part); rounds MC1..MCn are handed out by the backend in "complete" mode, one round per volunteer, parts
in order. Usage: make_complete_plans.py <triplets.csv> <sdyn_siblings.csv> <out_plans_complete.json> [n_rounds]"""
import sys, json, hashlib
import numpy as np, pandas as pd
SEED = 20261127; FRESH = 51; N_REP = 6; N_ATT = 3
TRIP, SIB, OUT = sys.argv[1:4]; N_ROUNDS = int(sys.argv[4]) if len(sys.argv) > 4 else 5
rng = np.random.default_rng(SEED)
T = pd.read_csv(TRIP); S = pd.read_csv(SIB)
keep_anchor = set(S[S.w1_level == "scene"].anchor)
T["eligible"] = (T.study == "main") | ((T.study == "sdyn") & T.anchor.str.split("__").str[0].isin(keep_anchor))
elig = T[T.eligible].reset_index(drop=True); att = T[T.study == "attention"].reset_index(drop=True)
trip = T.set_index("triplet_id"); plans = []
for r in range(1, N_ROUNDS + 1):
    ids = elig.triplet_id.tolist(); rng.shuffle(ids)
    chunks = [ids[i:i + FRESH] for i in range(0, len(ids), FRESH)]
    if len(chunks) > 1 and len(chunks[-1]) < FRESH // 2:
        tail = chunks.pop()
        for k, t in enumerate(tail): chunks[k % len(chunks)].append(t)
    for k, ch in enumerate(chunks):
        trials = []
        for tid in ch:
            x = trip.loc[tid]
            trials.append(dict(triplet_id=tid, study=x.study, anchor=x.anchor, B=x.B, C=x.C, B_side="left" if rng.random() < 0.5 else "right", is_repeat=False, is_attention=False, panel=0, repeat_of=None))
        a_ids = att.triplet_id.tolist(); rng.shuffle(a_ids)
        for tid in a_ids[:N_ATT]:
            x = trip.loc[tid]
            trials.append(dict(triplet_id=tid, study="attention", anchor=x.anchor, B=x.B, C=x.C, B_side="left" if rng.random() < 0.5 else "right", is_repeat=False, is_attention=True, panel=0, repeat_of=None))
        rng.shuffle(trials)
        cand = [i for i, t in enumerate(trials) if not t["is_attention"] and i < len(trials) * 2 // 3]
        for i in sorted(rng.choice(cand, N_REP, replace=False).tolist()):
            t = dict(trials[i]); t["is_repeat"] = True; t["B_side"] = "right" if t["B_side"] == "left" else "left"
            trials.insert(int(rng.integers(max(i + 10, len(trials) * 2 // 3), len(trials) + 1)), t)
        first = {}
        for i, t in enumerate(trials):
            if not t["is_repeat"]: first.setdefault(t["triplet_id"], i)
        for i, t in enumerate(trials):
            if t["is_repeat"]: t["repeat_of"] = first[t["triplet_id"]]; assert t["repeat_of"] < i
            t["trial_index"] = i
        plans.append(dict(plan_id=f"MC{r}_{k:02d}", round=f"MC{r}", panel=0, study="mixed", mode="complete", part=k + 1, n_parts=len(chunks), n_trials=len(trials), trials=trials))
meta = dict(seed=SEED, study="mixed", mode="complete", rounds=N_ROUNDS, n_eligible_triplets=int(len(elig)), parts_per_round=len(plans) // N_ROUNDS,
            trials_per_part=sorted({p["n_trials"] for p in plans}), trials_per_round=sum(p["n_trials"] for p in plans) // N_ROUNDS)
json.dump(dict(meta=meta, plans=plans), open(OUT, "w"), indent=0)
meta["sha256"] = hashlib.sha256(open(OUT, "rb").read()).hexdigest()
print(json.dumps(meta, indent=0))
