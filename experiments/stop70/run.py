"""Replay prefix-only stopping policies over the frozen thesis corpus."""
import argparse
import csv
import json
import math
import sys
from collections import Counter, deque
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import mpmath as mp
import arbacc.accelerators
import arbacc.envelopes
import arbacc.stopping
import arbacc.postprocess
from arbacc.core import AlgoState, Context, get
from arbacc.runner.run_accel import valid_estimate
from catalogue import CAT, synthetic_value
from inputs import Float64BackendBase, independent_reference, independent_term, Prefix


def trace(name, params, values, kind, ctx):
    rows = []
    if name == "original":
        total = 0.
        for m,x in enumerate(values,1):
            total = x if kind=="sequence" else total+x
            rows.append((m,total,True))
        return rows, "", None
    method = get("accelerators",name)(params=params)
    source = Prefix(values,kind)
    state = AlgoState(iteration=0,estimate=None,history=[],extra={})
    need = None
    try:
        while True:
            need = method.required_input(state)
            if need>len(values):
                break
            if rows and need<=rows[-1][0]:
                raise ValueError("non-increasing input requirement in stop70 pilot")
            source.limit = need
            state = method.step(source,state,ctx)
            if not math.isfinite(state.estimate):
                raise ArithmeticError("nonfinite estimate")
            rows.append((need,state.estimate,valid_estimate(state)))
    except (ArithmeticError,ValueError) as exc:
        return rows,f"{type(exc).__name__}: {exc}",need
    return rows,"",None


def decide(rows, policy, smoother, cfg, ctx):
    if policy=="budget":
        return None
    params = {**cfg["band"],"atol":cfg["atol"],"rtol":cfg["rtol"],"used_as":"stopping_criterion"}
    digits = policy=="digits_stable"
    detector = (get("stopping",policy)({"window":3,"min_digits":8}) if digits
                else get("envelopes",policy)(params))
    filters = {"median3":"trailing_median","mean3":"trailing_mean"}
    filt = get("postprocess",filters[smoother])({"window":3}) if smoother!="raw" else None
    window = deque(maxlen=3)
    history = deque(maxlen=3)
    for m,x,valid in rows:
        if not valid:
            window.clear()
            history.clear()
            if not digits:
                detector.observe(x,m,False)
            continue
        window.append(x)
        if smoother=="raw":
            y=x
        elif len(window)<3:
            continue
        else:
            y=filt.evaluate(window,ctx)
        if digits:
            history.append(y)
            if detector.should_stop(AlgoState(m,y,list(history),{}),ctx):
                return m,x
        else:
            detector.observe(y,m)
            if detector.says_stop():
                return m,x
    return None


def jumps(rows, cfg):
    """Flag each jump using only earlier differences on a contiguous valid run."""
    scale = deque(maxlen=cfg["jump_window"])
    prev = None
    for i,(m,x,valid) in enumerate(rows):
        if not valid:
            scale.clear()
            prev = None
            continue
        if prev is not None:
            delta = abs(x-prev)
            if len(scale)==scale.maxlen:
                threshold = max(float(cfg["atol"])+float(cfg["rtol"])*abs(prev),
                                cfg["jump_factor"]*median(scale))
                if delta>threshold:
                    yield i,m,prev,x,delta,threshold
            scale.append(delta)
        prev=x


def save(path,rows,fields=None):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows, keys):
    groups = {}
    for r in rows:
        groups.setdefault(tuple(r[k] for k in keys),[]).append(r)
    summary = []
    for key, group in groups.items():
        stops = [r for r in group if r["stopped"]]
        summary.append(dict(zip(keys,key), cases=len(group), stopped=len(stops),
                            on_target=sum(r["on_target"] for r in stops),
                            false_stops=sum(not r["on_target"] for r in stops),
                            target_at_return=sum(r["on_target"] for r in group),
                            failed_before_return=sum(r["end"]=="failure" for r in group),
                            median_stop_m=median([r["m"] for r in stops]) if stops else "",
                            saved_members=sum(r["saved"] for r in group)))
    return summary


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--config",type=Path,default=HERE/"double.json")
    cli.add_argument("--out",type=Path,required=True)
    args=cli.parse_args()
    cfg=json.loads(args.config.read_text(encoding="utf-8-sig"))
    budget=cfg["budget"]
    ctx=Context(Float64BackendBase(),15)
    cases={k:v for k,v in CAT.items() if v["group"]!="rump"}
    assert sorted(Counter(c["group"] for c in cases.values()).values())==[10]*7
    records=[]
    spikes=[]
    for seq,c in cases.items():
        synthetic=c["source"]=="synthetic"
        with mp.workdps(180):
            values=[float(synthetic_value(c,n) if synthetic else independent_term(c,n)) for n in range(budget)]
            truth=mp.mpf(1) if synthetic else independent_reference(c)
            target=mp.mpf(cfg["atol"])+mp.mpf(cfg["rtol"])*abs(truth)
        for method,params in cfg["methods"].items():
            rows,failure,failed_m=trace(method,params,values,c["kind"],ctx)
            for i,m,prev,x,delta,threshold in jumps(rows,cfg):
                with mp.workdps(180):
                    before, after = abs(mp.mpf(prev)-truth), abs(mp.mpf(x)-truth)
                    recovered = next((n for n,y,valid in rows[i+1:] if valid and abs(mp.mpf(y)-truth)<=before),None)
                spikes.append(dict(seq=seq,method=method,m=m,delta=delta,threshold=threshold,
                                   error_before=float(before),error_after=float(after),back_to_prejump_error_m=recovered))
            for policy,smoother in cfg["policies"]:
                signal=decide(rows,policy,smoother,cfg,ctx)
                m,x=signal or (rows[-1][:2] if rows else (None,None))
                with mp.workdps(180):
                    err=abs(mp.mpf(x)-truth) if x is not None else None
                    ok=err is not None and err<=target
                    err_text=mp.nstr(err,22) if err is not None else ""
                    ref_text=mp.nstr(truth,65)
                records.append(dict(seq=seq,group=c["group"],method=method,policy=policy,
                                    smoother=smoother,stopped=bool(signal),m=m,estimate=x,
                                    reference=ref_text,abs_error=err_text,on_target=ok,
                                    end="signal" if signal else ("failure" if failure else "budget"),
                                    saved=((failed_m if failure and failed_m else budget)-m) if signal else 0,
                                    shadow_failure=failure,shadow_failure_m=failed_m,
                                    shadow_last_m=rows[-1][0] if rows else None,
                                    flagged_steps=sum(not r[2] for r in rows)))
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/"config.json").write_text(json.dumps(cfg,indent=2))
    save(args.out/"cases.csv",records)
    save(args.out/"jumps.csv",spikes,["seq","method","m","delta","threshold","error_before","error_after","back_to_prejump_error_m"])
    for filename,keys in [("policies",["policy","smoother"]),("methods",["method","policy","smoother"]),
                          ("classes",["group","method","policy","smoother"])]:
        save(args.out/(filename+".csv"),summarize(records,keys))
    print(f"{len(cases)} sequences, {len(records)} comparisons -> {args.out}")


if __name__=="__main__":
    main()
