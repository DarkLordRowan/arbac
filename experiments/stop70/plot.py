"""Render comparisons from an existing stop70 result directory."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("directory",type=Path)
    folder=cli.parse_args().directory
    def read(name):
        with (folder/name).open(encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))
    policies=[r for r in read("policies.csv") if r["policy"]!="budget"]
    methods=[r for r in read("methods.csv") if r["policy"]=="range_band" and r["smoother"]=="raw"]
    fig,(ax,bx)=plt.subplots(1,2,figsize=(12,4.6),layout="constrained")
    names=[r["policy"]+" / "+r["smoother"] for r in policies]
    good=[int(r["on_target"]) for r in policies]
    bad=[int(r["false_stops"]) for r in policies]
    ax.barh(names,good,color="#357591",label="В допуске")
    ax.barh(names,bad,left=good,color="#bc5137",label="Вне допуска")
    ax.set_xlabel("Число первых сигналов")
    ax.set_title("Качество остановок")
    ax.legend()
    bx.barh([r["method"] for r in methods],[int(r["on_target"]) for r in methods],color="#357591")
    bx.set_xlabel("Остановок в допуске из 70 задач")
    bx.set_title("Огибающая min–max без сглаживания")
    for a in (ax,bx):
        a.invert_yaxis()
        a.spines[["top","right"]].set_visible(False)
    fig.savefig(folder/"stopping.png",dpi=170)

if __name__=="__main__":
    main()
