"""Build the editable PowerPoint from the current advisor briefing.

Uses standard PresentationML and the Python standard library; no Office automation.
"""

from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile


OUT = Path(__file__).with_name('Tez_Danisman_Sunumu_2026-12-25.pptx')
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
HEADER = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
NS = f'xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}"'
INK, NAVY, TEAL, GRAY, BG, WHITE, AMBER = '172C40', '102740', '007B79', '526578', 'FFFFFF', 'FFFFFF', 'A45C14'
SLIDES = []


def emu(value):
    return round(value * 914400)


def color(value):
    return f'<a:solidFill><a:srgbClr val="{value}"/></a:solidFill>'


class Slide:
    def __init__(self, title, label='TEZ İLERLEME GÖRÜŞMESİ', source=''):
        self.shapes = []
        self.n = 1
        self.rect(0, 0, 13.333, 7.5, BG)
        self.rect(0, 0, 13.333, .115, TEAL)
        self.text(.5, .25, 12.3, .32, label, 11, TEAL, True)
        self.text(.5, .66, 12.3, .78, title, 28, NAVY, True)
        self.rect(.5, 7.05, 12.33, .015, 'C9D4DB')
        self.text(.5, 7.12, 11.7, .27, source or '25.12.2026  /  Son ölçüm: 02.12.2026', 9, GRAY)
        self.text(12.15, 7.10, .68, .30, str(len(SLIDES)+1), 11, GRAY, True, 'r')
        SLIDES.append(self)

    def _shape(self, x, y, w, h, body, fill=None, line=None, rounded=False):
        self.n += 1
        geometry = 'roundRect' if rounded else 'rect'
        self.shapes.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{self.n}" name="Shape {self.n}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm><a:prstGeom prst="{geometry}"><a:avLst/></a:prstGeom>{color(fill) if fill else "<a:noFill/>"}<a:ln>{color(line) if line else "<a:noFill/>"}</a:ln></p:spPr>{body}</p:sp>')

    def rect(self, x, y, w, h, fill, line=None, rounded=False):
        self._shape(x, y, w, h, '', fill, line, rounded)

    def text(self, x, y, w, h, value, size=18, fg=INK, bold=False, align='l', fill=None, margin=.02):
        paragraphs = []
        for line in value.split('\n'):
            paragraphs.append(f'<a:p><a:pPr algn="{align}"/><a:r><a:rPr lang="tr-TR" sz="{round(size*100)}" b="{int(bold)}">{color(fg)}<a:latin typeface="Calibri"/></a:rPr><a:t>{escape(line)}</a:t></a:r><a:endParaRPr lang="tr-TR" sz="{round(size*100)}"/></a:p>')
        inset = emu(margin)
        body = f'<p:txBody><a:bodyPr wrap="square" anchor="ctr" lIns="{inset}" tIns="{inset}" rIns="{inset}" bIns="{inset}"/><a:lstStyle/>{"".join(paragraphs)}</p:txBody>'
        self._shape(x, y, w, h, body, fill)

    def card(self, x, y, w, h, heading, body, accent=TEAL, size=17):
        self.rect(x, y, w, h, WHITE, 'D6E0E5', True)
        self.rect(x+.02, y+.12, .055, h-.24, accent)
        self.text(x+.22, y+.14, w-.42, .48, heading, 19, accent, True)
        self.text(x+.22, y+.72, w-.44, h-.87, body, size)

    def table(self, x, y, widths, rows, row_h=.58, size=15):
        for i, row in enumerate(rows):
            xx = x
            for j, val in enumerate(row):
                bg = NAVY if i == 0 else (WHITE if i % 2 else 'E4EDF0')
                self.text(xx, y+i*row_h, widths[j]-.015, row_h-.016, val, size, WHITE if i == 0 else INK, i == 0 or j == 0, 'l' if j==0 else 'c', bg, .095)
                xx += widths[j]

    def footer(self, value):
        self.text(.62, 6.52, 12.1, .39, value, 14, TEAL, True)

    def xml(self):
        return HEADER + f'<p:sld {NS}><p:cSld><p:spTree>{group_root()}{"".join(self.shapes)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'


def group_root():
    return '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'


import re
import csv
import json
import statistics
import sys
from pathlib import Path

# Narration is the single source for tables and slide titles.
HERE = Path(__file__).resolve().parent
NARRATION = HERE / "BENIM_AGZIMDAN_TEZ_ANLATIMI.md"
WIDTHS = {
    "Problem": [2.15,5.05,5.0],
    "Araştırma sorusu": [2.6,5.2,4.4],
    "Related work": [2.4,4.9,4.9],
    "Experiment design": [3.3,8.9],
    "Evaluation sets": [3.0,4.45,4.75],
    "Curriculum Learning": [2.15,4.20,4.35,1.50],
    "Curriculum results": [1.15,1.45,2.00,1.90,1.90,1.90,1.90],
    "DRL algorithms": [2.70,4.75,4.75],
    "Training variants": [3.45,5.15,3.60],
    "Curriculum motivation": [2.4,9.8],
    "Hard sampling": [2.4,9.8],
    "PLR rationale": [2.4,9.8],
    "Deadline shaping": [2.4,9.8],
    "PER rationale": [2.4,9.8],
    "PPO training results": [2.0,2.1,2.1,2.6,3.4],
    "DQN training results": [2.0,2.1,2.1,3.0,3.0],
    "Validation comparison": [4.1,2.025,2.025,2.025,2.025],
    "Preview results": [3.45,1.95,1.75,1.65,1.65,1.75],
    "Training ablation": [3.25,2.2,2.25,2.25,2.25],
    "Semantic extraction": [5.85,3.25,3.10],
    "Contract validation": [6.0,3.1,3.1],
    "Integration pilot": [3.45,1.75,1.75,1.75,1.75,1.75],
    "Matched semantic results": [5.6,3.3,3.3],
    "Matched integration": [3.45,1.95,1.75,1.65,1.65,1.75],
    "Matched ablation": [3.45,1.75,1.75,1.75,1.75,1.75],
    "Matched end-to-end": [3.45,1.95,1.75,1.65,1.65,1.75],
    "Scheduling results": [3.4,2.5,2.1,2.1,2.1],
    "Hard scenario results": [3.10,2.05,2.00,1.65,1.70,1.70],
    "Verification": [4.0,3.2,2.5,2.5],
    "Training strategy": [3.55,2.10,2.25,2.15,2.15],
    "Scale results": [2.25,2.75,2.4,2.4,2.4],
    "Araştırma planı": [3.5,8.7],
    "Danışman görüşmesi": [3.2,9.0],
    "Hardware-informed simulation parameters": [3.3,2.97,2.97,2.96],
    "State, action and reward": [2.7,9.5],
    "Literature-based improvements": [4.2,8.0],
    "İlk CPU tahsisi deneyinde ne öğrendim?": [4.7,2.5,2.5,2.5],
    "Koşullu izin mekanizmasının ilk sonuçları": [4.1,2.7,2.7,2.7],
    "Task list: 30 Aralık ilerleme durumu": [4.1,8.1],
}
SOURCES = {
    "Related work": "Numaralı kaynaklar ve tam künyeler sunumun ekinde · 29.12.2026",
    "Simulation topology": "hardware_network_100_dev/manifest.json · hardware_informed_v1",
    "Experiment design": "hardware_network_100_dev/manifest.json",
    "Evaluation sets": "Training, semantic and simulation manifests · research protocol",
    "Curriculum Learning": "Bengio et al. [10], 2009 · run_workflow_rl_comparison.py",
    "Curriculum results": "hardware_network_100_stage_dev / stage_control · stage_comparison_0.json",
    "DRL algorithms": "Schulman et al. [8] · van Hasselt et al. [9] · Huang & Ontañón [11]",
    "Training variants": "Curriculum Learning [10] · PLR [15] · PER [16] · experiment manifests",
    "Curriculum motivation": "Bengio et al. [10], 2009 · Ma et al. [22], 2025 · curriculum_stage / make_sim",
    "Hard sampling": "Bengio et al. [10] · Paknejad et al. [21] · Ma et al. [22] · make_sim",
    "PLR rationale": "Jiang et al. [15], 2021 · Teoh et al. [23], 2025 · PrioritizedLevelReplay",
    "Deadline shaping": "Ng et al. [20], 1999 · Paknejad et al. [21], 2025 · Shafaie et al. [6], 2026",
    "PER rationale": "Schaul et al. [16], 2016 · Han et al. [24], 2025 · PrioritizedTransitionReplay",
    "PPO training results": "checkpoint histories · 5 matched training seeds · 30.12.2026",
    "DQN training results": "checkpoint histories · 5 matched training seeds · 30.12.2026",
    "Validation comparison": "42 validation scenarios · aynı 4.200 görev · eğitim sonu ölçümü",
    "Preview results": "hardware_network_100_plr_preview/ · hardware_network_100_deadline_per_preview/",
    "Training ablation": "Aynı 42 scenario · beş seed · iki preview run arasındaki eşleşmiş farklar",
    "Semantic extraction": "qwen_workflow_v4_development_eval/results.json",
    "Contract validation": "qwen_workflow_v4_validated_dev/ ve qwen_workflow_v4_validated_holdout/ · results.json",
    "Integration pilot": "qwen_drl_pipeline_dev/ · qwen_drl_pipeline_validated_dev/",
    "Matched semantic results": "qwen_matched_4200_eval/results.json · qwen_matched_4200_validated/results.json",
    "Matched integration": "qwen_matched_4200_reference/ · qwen_matched_4200_reference_per/",
    "Matched ablation": "qwen_matched_4200_reference* · qwen_matched_4200_pipeline_raw* · qwen_matched_4200_pipeline_validated*",
    "Matched end-to-end": "qwen_matched_4200_pipeline_validated/ · qwen_matched_4200_pipeline_validated_per/",
    "Scheduling results": "hardware_network_100_dev/seed_*/results.json · 378 scenarios",
    "Workload analysis": "hardware_network_100_dev/seed_*/results.json · post-hoc subgroup",
    "Hard scenario results": "hardware_network_100_dev/seed_*/results.json · 5 training seeds · post-hoc subgroup",
    "Verification": "hardware_network_100_dev/seed_*/results.json · verification subgroup",
    "Training strategy": "hardware_network_100_dev/ · hardware_network_100_hard_pilot/ · hardware_network_100_hard_repeats/",
    "Scale results": "hardware_network_scale_transfer/ · common scenario snapshot · 30.12.2026 09.31",
}

SCOPES = {
    "Curriculum results": "4.200 VALIDATION · 1 SEED",
    "Curriculum motivation": "4.200 VALIDATION · 1 SEED",
    "Hard sampling": "4.200 DEV PREVIEW · 5 SEED",
    "PLR rationale": "4.200 DEV PREVIEW · 5 SEED",
    "Deadline shaping": "4.200 DEV PREVIEW · 5 SEED",
    "PER rationale": "4.200 DEV PREVIEW · 5 SEED",
    "PPO training results": "4.200 VALIDATION · TRAINING END",
    "DQN training results": "4.200 VALIDATION · TRAINING END",
    "Validation comparison": "4.200 VALIDATION · TRAINING END",
    "Preview results": "4.200 DEV PREVIEW · REFERENCE CONTRACT",
    "Training ablation": "4.200 DEV PREVIEW · REFERENCE CONTRACT",
    "Semantic extraction": "3.240 DEVELOPMENT METNİ · QWEN",
    "Contract validation": "3.240 DEVELOPMENT / 6.480 HOLDOUT METNİ",
    "Integration pilot": "2.100 PILOT · MEDIAN DEADLINE 5.428 MS",
    "Matched semantic results": "4.200 MATCHED METİN · SEMANTIC ACCURACY",
    "Matched integration": "4.200 MATCHED GÖREV · REFERENCE CONTRACT",
    "Matched ablation": "4.200 MATCHED GÖREV · ÜÇ CONTRACT KOŞULU",
    "Matched end-to-end": "4.200 MATCHED GÖREV · QWEN + VALIDATOR",
    "Scheduling results": "37.800 FULL DEVELOPMENT · CL · REFERENCE",
    "Workload analysis": "37.800 FULL DEVELOPMENT · CL · REFERENCE",
    "Hard scenario results": "8.100 ZOR GÖREV · CL · REFERENCE",
    "Verification": "37.800 FULL DEVELOPMENT · CL · REFERENCE",
    "Training strategy": "37.800 FULL DEVELOPMENT · CL / HS · REFERENCE",
    "Scale results": "CL TRANSFER · 2 SEED · ARA SNAPSHOT",
    "İlk CPU tahsisi deneyinde ne öğrendim?": "ÖNCEKİ PROTOTİP · 113.400 GÖREV/YÖNTEM",
    "Koşullu izin mekanizmasının ilk sonuçları": "ÖNCEKİ PROTOTİP · 113.400 GÖREV/YÖNTEM",
}

METHOD_LINKS = {
    "Curriculum motivation": (("Bengio et al. (2009) — Curriculum Learning", "https://icml.cc/2009/papers/119.pdf"), ("Ma et al. (2025) — Ad Hoc Networks", "https://doi.org/10.1016/j.adhoc.2025.104006")),
    "Hard sampling": (("Ma et al. (2025) — MEC curriculum", "https://doi.org/10.1016/j.adhoc.2025.104006"), ("Paknejad et al. (2025) — deadline-aware MEC", "https://arxiv.org/abs/2507.09341")),
    "PLR rationale": (("Jiang et al. (2021) — ICML PLR", "https://proceedings.mlr.press/v139/jiang21b.html"), ("Teoh et al. (2025) — Novelty / UED", "https://arxiv.org/abs/2502.05726")),
    "Deadline shaping": (("Ng et al. (1999) — Reward Shaping", "https://people.eecs.berkeley.edu/~pabbeel/cs287-fa09/readings/NgHaradaRussell-shaping-ICML1999.pdf"), ("Paknejad et al. (2025)", "https://arxiv.org/abs/2507.09341"), ("Shafaie et al. (2026)", "https://arxiv.org/abs/2612.17007")),
    "PER rationale": (("Schaul et al. (2016) — ICLR PER", "https://arxiv.org/abs/1511.05952"), ("Han et al. (2025) — MEC prioritized replay", "https://doi.org/10.1016/j.engappai.2025.112653")),
}

def picture(slide, name):
    path = HERE.parent / "advisor_assets" / name
    slide.media = path
    slide.n += 1
    slide.shapes.append(
        f'<p:pic><p:nvPicPr><p:cNvPr id="{slide.n}" name="{name}"/>'
        '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
        '<p:blipFill><a:blip r:embed="rIdImage"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>'
        f'<a:xfrm><a:off x="{emu(2.25)}" y="{emu(1.50)}"/><a:ext cx="{emu(8.84)}" cy="{emu(4.86)}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
    )

def parse_sections():
    for part in re.split(r"(?m)^## ", NARRATION.read_text(encoding="utf-8-sig"))[1:]:
        title, content = part.split("\n",1)
        label, name = title.split(" | ",1)
        lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
        table = [[v.strip() for v in ln.strip("|").split("|")] for ln in lines
                 if ln.startswith("|") and not re.fullmatch(r"[| :\-]+",ln)]
        takeaway = next((ln[2:] for ln in lines if ln.startswith("> ")), "")
        yield label,name,lines,table,takeaway,content

def verify_results():
    """Verify the numeric result tables against the local experiment artifacts."""
    root = HERE.parents[1] / "artifacts/workflow_v1"
    tables = {name if label == "Appendix" else label: rows[1:]
              for label,name,_,rows,_,_ in parse_sections() if rows}

    def read(path):
        return json.loads((root / path).read_text(encoding="utf-8"))

    def number(value):
        return float(value.split("±")[0].split(" (")[0].replace("−","-")
                     .replace(".","").replace(",",".").replace("%","").strip())

    def check(value, expected):
        if abs(number(value)-expected) > .011:
            raise ValueError(f"Slide data mismatch: {value} vs {expected:.5f}")

    def check_row(row, expected, offset=1):
        for value, metric in zip(row[offset:],expected,strict=True):
            check(value,metric)

    def aggregate(rows):
        n = sum(r["tasks"] for r in rows)
        return (100*sum(r["successes"] for r in rows)/n,
                sum(r["mean_device_energy_mj"]*r["tasks"] for r in rows)/n,
                sum(r["mean_latency_ms"]*r["tasks"] for r in rows)/n,
                100*sum(r["hard_violations"] for r in rows)/n)

    def hard(r):
        return r["cell"][1]<=1.4 and r["cell"][3]>=2.5

    def stats(runs,method):
        records = [r for run in runs for r in run if method in r]
        a = aggregate([r[method] for r in records])
        h = aggregate([r[method] for r in records if hard(r)])
        return a[0],h[0],*a[1:]

    def seed_runs(folder):
        return [read(f.relative_to(root)) for f in sorted((root/folder).glob("seed_*/results.json"))]

    cl_stage=read("hardware_network_100_stage_dev/stage_comparison_0.json")
    mixed=read("hardware_network_100_stage_control/stage_comparison_0.json")
    for row,c,m in zip(tables["Curriculum results"],cl_stage,mixed,strict=True):
        check_row(row,[c["steps"],100*c["greedy_energy_wait"],100*c["ppo"],100*m["ppo"],100*c["dqn"],100*m["dqn"]])
    training=("hardware_network_100_dev","hardware_network_100_hard_repeats",
              "hardware_network_100_plr","hardware_network_100_deadline_per")
    means={}
    for method,label in (("ppo","PPO training results"),("dqn","DQN training results")):
        means[method]=[]
        for j,folder in enumerate(training,1):
            vals=[]
            for seed in range(5):
                path=root/folder/f"seed_{seed:02d}"/f"checkpoint_history_{seed}.json"
                if j==2 and seed==0:path=root/"hardware_network_100_hard_pilot/checkpoint_history_0.json"
                val=100*next(x["success_rate"] for x in read(path.relative_to(root)) if x["method"]==method and x["steps"]==65536)
                check(tables[label][seed][j],val);vals.append(val)
            means[method].append(statistics.mean(vals));check(tables[label][-1][j],means[method][-1])
    base=100*cl_stage[-1]["greedy_energy_wait"]
    for i,row in enumerate(tables["Validation comparison"]):
        if i==0:
            check(row[1],base);check(row[3],base);continue
        for col,method in ((1,"ppo"),(3,"dqn")):
            if row[col]!="—":
                val=means[method][min(i-1,3)];check(row[col],val);check(row[col+1],val-base)

    keys=("success_percent","hard_success_percent","energy_mj","latency_ms","violation_percent")
    with (root/"hardware_network_100_plr_preview/variant_comparison.csv").open(encoding="utf-8") as f:
        preview=[[float(row[k]) for k in keys] for row in csv.DictReader(f)]
    for method,i in (("ppo",4),("dqn",8)):
        runs=[read(f.relative_to(root))["rows"] for f in sorted((root/"hardware_network_100_deadline_per_preview").glob(f"{method}_seed*.json"))]
        if len(runs)!=5 or any(len(run)!=42 for run in runs):raise ValueError("Incomplete preview source")
        preview.insert(i,stats(runs,method))
    for row,expected in zip(tables["Preview results"],preview,strict=True):check_row(row,expected)
    for row,a,b in zip(tables["Training ablation"],(1,2,3,5,6,5),(2,3,4,6,7,8),strict=True):
        for cell,before,after in zip(row[1:],preview[a][:4],preview[b][:4],strict=True):
            v,rest=cell.split(" → "); w,delta=rest.split(" (Δ ")
            check(v,before);check(w,after);check(delta.rstrip(")"),after-before)

    raw=read("qwen_workflow_v4_development_eval/results.json")
    for row,key in zip(tables["Semantic extraction"],("deadline_ms","base_tiers","verified_tiers","exact_contract"),strict=True):
        rec=raw["metrics"][key]
        if row[1].replace(".","")!=f'{rec["correct"]} / {rec["total"]}':raise ValueError("Semantic count mismatch")
        check(row[2],100*rec["accuracy"])
    for label,path,matched in (("Contract validation","qwen_workflow_v4_validated_dev/results.json",False),("Matched semantic results","qwen_matched_4200_validated/results.json",True)):
        d=read(path);rows=tables[label]
        check_row(rows[0],[100*d["raw_metrics"]["exact_contract"]["accuracy"],100*d["metrics"]["exact_contract"]["accuracy"]])
        if matched:check_row(rows[1],[100*d["raw_metrics"]["deadline_ms"]["accuracy"],100*d["metrics"]["deadline_ms"]["accuracy"]])
        fields=["base_tiers_overgrant","verified_tiers_overgrant","stage_mismatch"]
        if matched:fields.append("verified_tiers_undergrant")
        for row,key in zip(rows[2 if matched else 1:],fields,strict=True):
            check_row(row,[d["raw_failures"].get(key,0),d["validated_failures"].get(key,0)])
    for i,method in enumerate(("greedy","ppo","dqn")):
        vals=[]
        for folder,condition in (("qwen_drl_pipeline_dev","reference_contract"),("qwen_drl_pipeline_dev","qwen_contract"),("qwen_drl_pipeline_validated_dev","qwen_contract")):
            records=[r for file in (root/folder).glob(f"{method}_seed*.json") for r in read(file.relative_to(root)) if r["condition"]==condition]
            vals.append(aggregate(records))
        check_row(tables["Integration pilot"][i],[v[0] for v in vals]+[vals[1][3],vals[2][3]])
    for i,method in enumerate(("greedy","ppo","dqn","dqn")):
        suffix="_per" if i==3 else ""
        folder=root/("qwen_matched_4200_reference"+suffix)
        records=[r for f in folder.glob(f"{method}_seed*.json") for r in read(f.relative_to(root))]
        a=aggregate(records);h=aggregate([r for r in records if r["deadline_factor"]<=1.4 and r["offered_load"]>=2.5])
        check_row(tables["Matched integration"][i],[a[0],h[0],*a[1:]])
        raw=[r for f in (root/("qwen_matched_4200_pipeline_raw"+suffix)).glob(f"{method}_seed*.json") for r in read(f.relative_to(root))]
        validated=[r for f in (root/("qwen_matched_4200_pipeline_validated"+suffix)).glob(f"{method}_seed*.json") for r in read(f.relative_to(root))]
        b=aggregate(raw);c=aggregate(validated)
        check_row(tables["Matched ablation"][i],[a[0],b[0],c[0],b[3],c[3]])
        h=aggregate([r for r in validated if r["deadline_factor"]<=1.4 and r["offered_load"]>=2.5])
        check_row(tables["Matched end-to-end"][i],[c[0],h[0],*c[1:]])

    cl=seed_runs("hardware_network_100_dev")
    hs=[read("hardware_network_100_hard_pilot/results.json"),*seed_runs("hardware_network_100_hard_repeats")]
    for i,method in enumerate(("greedy_energy","ppo","dqn")):
        runs=[[r for r in run if method in r] for run in cl];records=[r for run in runs for r in run]
        a=aggregate([r[method] for r in records]);h=aggregate([r[method] for r in records if hard(r)]);o=aggregate([r[method] for r in records if not hard(r)])
        check_row(tables["Scheduling results"][i],a);check_row(tables["Workload analysis"][i],[h[0],o[0]])
        scores=[aggregate([r[method] for r in run if hard(r)])[0] for run in runs if run]
        row=tables["Hard scenario results"][i]; bounds=row[1].split("–")
        check(bounds[0],min(scores));check(bounds[-1],max(scores));check_row(row,h[1:],offset=3)
        for j,v in enumerate(("all_pass","honest_mixed","false_approval")):
            check(tables["Verification"][j][i+1],sum(r[method]["hard_violations"] for r in records if r["cell"][2]==v)/len(scores))
    for i,(runs,method) in enumerate(((cl,"greedy_energy"),(cl,"ppo"),(hs,"ppo"),(cl,"dqn"),(hs,"dqn"))):
        check_row(tables["Training strategy"][i],stats(runs,method)[:4])
    for row in tables["Scale results"]:
        size=int(row[0].replace(".","")); count=int(row[1].split("/")[0])
        runs=[{r["scenario_seed"]:r for r in read(f"hardware_network_scale_transfer/{size}/seed_{seed:02d}/results.json")} for seed in (0,4)]
        common=sorted(set(runs[0]) & set(runs[1]))[:count]
        if len(common)!=count:raise ValueError("Incomplete scale snapshot")
        for i,method in enumerate(("greedy_energy","ppo","dqn"),2):
            check(row[i],aggregate([run[k][method] for run in (runs[:1] if method=="greedy_energy" else runs) for k in common])[0])
    cpu=read("cpu_benchmark_verified/summary.json")["methods"]
    for row,key in zip(tables["İlk CPU tahsisi deneyinde ne öğrendim?"],("edf_fixed","edf_dynamic","edf_adaptive","fifo_fixed","fifo_dynamic"),strict=True):
        d=cpu[key];check_row(row,[100*d["micro_success_rate"],d["mean_latency_ms"],d["mean_device_energy_mj"]])
    relaxed=read("conditional_wait_relaxed/summary.json")["methods"];stress=read("conditional_wait_stress/summary.json")["methods"]
    for row,key in zip(tables["Koşullu izin mekanizmasının ilk sonuçları"],("strict_dynamic_wait","loose_dynamic_wait","conditional_dynamic_wait"),strict=True):
        check_row(row,[100*stress[key]["micro_success_rate"],100*relaxed[key]["micro_success_rate"],100*relaxed[key]["micro_hard_violation_rate"]])
    print("Verified the quantitative experiment tables against source records.")


if "--verify-results" in sys.argv or "--verify-only" in sys.argv:
    verify_results()
    if "--verify-only" in sys.argv:
        sys.exit(0)


def chart(slide, rows):
    colors = ["82939E",TEAL,"284D74"]
    for i, (x, header) in enumerate(((.55,"High load / short deadline"),(6.80,"Other scenarios"))):
        slide.text(x,1.72,5.9,.43,header+" (%)",18,NAVY,True)
        for j,row in enumerate(rows[1:]):
            top=2.25+j*.96
            value=float(row[i+1].replace(",","."))
            slide.text(x,top,2.5,.35,row[0],15)
            slide.rect(x+2.58,top+.025,2.45,.28,"EFF4F6")
            slide.rect(x+2.58,top+.025,2.45*value/100,.28,colors[j])
            slide.text(x+5.04,top-.02,.80,.36,row[i+1],15,NAVY,True,"r")
    slide.text(.55,4.88,6.0,.43,"PPO +15,58 pp  ·  DQN +17,76 pp",19,TEAL,True)
    slide.text(6.80,4.88,5.9,.43,"Başarı farkları 0,4 pp'nin altında",17,GRAY,True)
    slide.text(.55,5.55,12,.46,"81 yoğun senaryo / 8.100 görev  •  Diğer 297 senaryo / 29.700 görev",17,GRAY)

for i,(label,title,lines,rows,takeaway,notes) in enumerate(parse_sections()):
    scope = SCOPES.get(label,SCOPES.get(title))
    s=Slide(title,label.upper()+(f" / {scope}" if scope else ""),SOURCES.get(label,"Tez ilerleme görüşmesi · 30.12.2026"))
    s.notes=notes
    s.links=[]
    s.media=None
    if i==0:
        s.text(.75,1.75,11.9,2.75,lines[0],33,NAVY,True)
        s.rect(.75,4.8,11.9,.025,TEAL)
        s.text(.75,5.02,11.85,1.02,takeaway,24,TEAL,True)
        s.text(.75,6.30,11.85,.4,"Mobile Edge Computing | Semantic-aware Task Offloading | Dynamic CPU Allocation",15,GRAY)
    elif label in ("System design","Simulation topology"):
        picture(s,"mec_semantik_mimari.png" if label=="System design" else "mec_topoloji_50_5_1.png")
        s.footer(takeaway)
    elif label=="Workload analysis":
        chart(s,rows)
        s.footer(takeaway)
    elif label=="Curriculum Learning":
        s.text(.55,1.62,12.2,.65,lines[0],19,TEAL,True)
        s.table(.55,2.42,WIDTHS[label],rows,.92,16)
        s.footer(takeaway)
    elif label=="Curriculum results":
        s.table(.55,1.74,WIDTHS[label],rows,.80,16)
        s.text(.62,5.14,12.0,.42,"PPO: ilk aşamada +31,24 puan, eğitim sonunda −0,02 puan",19,NAVY,True)
        s.text(.62,5.65,12.0,.42,"DQN: eğitim sonunda −5,36 puan",18,GRAY)
        s.footer(takeaway)
    elif label=="DRL algorithms":
        s.table(.55,1.74,WIDTHS[label],rows,1.20,17)
        s.footer(takeaway)
    elif label=="Training variants":
        s.table(.55,1.74,WIDTHS[label],rows,.76,14)
        s.footer(takeaway)
    elif label=="Training ablation":
        display = [rows[0]] + [[row[0]] + [cell.replace(" (Δ ", "\nΔ ").rstrip(")") for cell in row[1:]] for row in rows[1:]]
        s.table(.55,1.69,WIDTHS[label],display,.62,13)
        s.text(.62,6.13,12.0,.30,"Energy Greedy + Wait: %70,40 başarı · %36,22 zor görev · 85,01 mJ · 186,61 ms",12,GRAY)
        s.footer(takeaway)
    elif rows:
        widths=WIDTHS.get(label,WIDTHS.get(title))
        if i==1:
            s.text(.55,1.6,12.18,.62,lines[0],18,TEAL,True)
            s.table(.55,2.35,widths,rows,.66,17)
        else:
            count=len(rows)
            height=min(.93 if label in ("Related work","Araştırma planı","Danışman görüşmesi") else .78,4.55/count)
            size=17 if count<=5 else 15
            if label in ("Preview results","Evaluation sets"):
                size=13
            if label=="Related work":
                height=1.05
                size=17
            s.table(.55,1.74,widths,rows,height,size)
        if label=="Experiment design":
            s.text(.62,5.05,12.0,.45,"Common decision setting",18,NAVY,True)
            s.text(.62,5.53,12.0,.55,"Wait • Device energy • Deadline • Permission constraints • Dynamic CPU allocation",17,GRAY)
        elif label=="Scheduling results":
            s.text(.62,5.25,12.0,.55,"Energy Greedy + Wait’e göre: PPO +3,62 puan | DQN +3,87 puan",19,NAVY,True)
        elif label=="Hard scenario results":
            s.text(.62,5.05,12.0,.45,"PPO: Greedy’ye göre %2,9, DQN’e göre %22,1 daha az cihaz enerjisi",18,TEAL,True)
            s.text(.62,5.58,12.0,.44,"DQN, PPO’ya göre daha düşük gecikme ve izin ihlali oranı sağladı.",17,GRAY)
        elif label=="Semantic extraction":
            s.text(.62,5.82,12.0,.43,"Aynı development metinlerinde: Qwen v3 %36,23 → Qwen v4 %80,68",17,TEAL,True)
        elif label=="Contract validation":
            s.text(.62,5.81,12.0,.43,"6.480 bağımsız holdout: %98,70 → %98,70 · 75 yanlış kabul devam ediyor",15,GRAY)
        elif label in METHOD_LINKS:
            links = METHOD_LINKS[label]
            width = 12.0 / len(links)
            for index,(link_text,url) in enumerate(links,1):
                rid = f"rIdMethodSource{index}"
                s.text(.62+(index-1)*width,5.82,width-.10,.43,link_text,13,TEAL)
                s.links.append((rid,url))
                s.shapes[-1]=s.shapes[-1].replace("</a:rPr>",f'<a:hlinkClick r:id="{rid}"/></a:rPr>')
        if takeaway:
            s.footer(takeaway)
    elif label=="References":
        refs=[ln for ln in lines if re.match(r"^\[\d+\]",ln) and " https://" in ln]
        height=min(1.06,5.1/len(refs))
        for j,ln in enumerate(refs):
            cite,url=ln.rsplit(" https://",1)
            y=1.69+j*height
            s.text(.62,y,12.02,height*.68,cite,16 if len(refs)<=5 else 14,NAVY)
            s.text(.62,y+height*.68,12.02,height*.28,"https://"+url,12,TEAL)
            rid="rIdLink"+str(j+1)
            s.links.append((rid,"https://"+url))
            s.shapes[-1]=s.shapes[-1].replace("</a:rPr>",f'<a:hlinkClick r:id="{rid}"/></a:rPr>')
    elif label=="Appendix":
        questions=[ln for ln in lines if ln.startswith("**")]
        for j,ln in enumerate(questions):
            question,answer=ln[2:].split("**",1)
            y=1.68+j*1.30
            s.text(.6,y,12,.34,question,18,TEAL,True)
            s.text(.6,y+.38,12,.85,answer.strip(),16)
    else:
        for j,entry in enumerate(ln for ln in lines if ln.startswith("- ")):
            s.text(.62,1.72+j*.57,12.02,.50,re.sub(r"\[([^\]]+)\]\([^)]+\)",r"\1",entry[2:]),18,NAVY)
        s.footer(takeaway)


def rels(items):
    return HEADER+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="{i}" Type="{t}" Target="{target}"{(' TargetMode="External"' if t.endswith('/hyperlink') else '')}/>' for i,t,target in items)+'</Relationships>'


def office_rel(name):
    return R+'/'+name


clr_map = 'accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" bg1="lt1" bg2="lt2" folHlink="folHlink" hlink="hlink" tx1="dk1" tx2="dk2"'
theme_colors = {'dk1':NAVY,'lt1':WHITE,'dk2':INK,'lt2':BG,'accent1':TEAL,'accent2':AMBER,'accent3':'527DA3','accent4':'7A919C','accent5':'A0C3C0','accent6':'DADFE4','hlink':'0067B0','folHlink':'6D4B8B'}
scheme = ''.join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k,v in theme_colors.items())
font = '<a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/>'
fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
line = '<a:ln w="9525" cap="flat" cmpd="sng" algn="ctr">'+fill+'<a:prstDash val="solid"/></a:ln>'
theme = HEADER+f'<a:theme xmlns:a="{A}" name="Thesis"><a:themeElements><a:clrScheme name="Thesis">{scheme}</a:clrScheme><a:fontScheme name="Calibri"><a:majorFont>{font}</a:majorFont><a:minorFont>{font}</a:minorFont></a:fontScheme><a:fmtScheme name="Thesis"><a:fillStyleLst>{fill*3}</a:fillStyleLst><a:lnStyleLst>{line*3}</a:lnStyleLst><a:effectStyleLst>{"<a:effectStyle><a:effectLst/></a:effectStyle>"*3}</a:effectStyleLst><a:bgFillStyleLst>{fill*3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>'
master = HEADER+f'<p:sldMaster {NS}><p:cSld name="Master"><p:spTree>{group_root()}</p:spTree></p:cSld><p:clrMap {clr_map}/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>'
layout = HEADER+f'<p:sldLayout {NS} type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>{group_root()}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'
def note_shape(id_, role, value="", index=""):
    x,y,w,h = (.6,.5,6.3,3.54) if role=="sldImg" else (.6,4.3,6.3,5.0)
    parts = "".join(f'<a:p><a:r><a:rPr lang="tr-TR" sz="1200"/><a:t>{escape(v)}</a:t></a:r></a:p>' for v in value.splitlines() if v.strip()) or "<a:p/>"
    return f'<p:sp><p:nvSpPr><p:cNvPr id="{id_}" name="{role}"/><p:cNvSpPr/><p:nvPr><p:ph type="{role}"{index}/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/>{parts}</p:txBody></p:sp>'

def notes_content(slide):
    value = "\n".join(ln.replace("**","") for ln in slide.notes.splitlines() if not ln.startswith(("|","![","> ")))
    return HEADER+f'<p:notes {NS}><p:cSld><p:spTree>{group_root()}{note_shape(2,"sldImg")}{note_shape(3,"body",value,chr(32)+"idx="+chr(34)+"1"+chr(34))}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>'

notes_master = HEADER+f'<p:notesMaster {NS}><p:cSld><p:spTree>{group_root()}{note_shape(2,"sldImg")}{note_shape(3,"body",index=chr(32)+"idx="+chr(34)+"1"+chr(34))}</p:spTree></p:cSld><p:clrMap {clr_map}/><p:notesStyle/></p:notesMaster>'

slide_ids = ''.join(f'<p:sldId id="{256+i}" r:id="rId{i+2}"/>' for i in range(len(SLIDES)))
pres = HEADER+f'<p:presentation {NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:notesMasterIdLst><p:notesMasterId r:id="rIdNotes"/></p:notesMasterIdLst><p:sldIdLst>{slide_ids}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000" type="screen16x9"/><p:notesSz cx="6858000" cy="9144000"/><p:defaultTextStyle/></p:presentation>'
types = {'/ppt/presentation.xml':'presentation.main','/ppt/slideMasters/slideMaster1.xml':'slideMaster','/ppt/slideLayouts/slideLayout1.xml':'slideLayout'}
types.update({f'/ppt/slides/slide{i}.xml':'slide' for i in range(1,len(SLIDES)+1)})
types['/ppt/notesMasters/notesMaster1.xml'] = 'notesMaster'
types.update({f'/ppt/notesSlides/notesSlide{i}.xml':'notesSlide' for i in range(1,len(SLIDES)+1)})
ct = HEADER+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'+''.join(f'<Override PartName="{part}" ContentType="application/vnd.openxmlformats-officedocument.presentationml.{kind}+xml"/>' for part,kind in types.items())+'<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/></Types>'
with ZipFile(OUT,'w',ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml',ct)
    z.writestr('_rels/.rels',rels([('rId1',office_rel('officeDocument'),'ppt/presentation.xml')]))
    z.writestr('ppt/presentation.xml',pres)
    z.writestr('ppt/_rels/presentation.xml.rels',rels([('rId1',office_rel('slideMaster'),'slideMasters/slideMaster1.xml'),('rIdNotes',office_rel('notesMaster'),'notesMasters/notesMaster1.xml')]+[(f'rId{i+1}',office_rel('slide'),f'slides/slide{i}.xml') for i in range(1,len(SLIDES)+1)]))
    z.writestr('ppt/slideMasters/slideMaster1.xml',master)
    z.writestr('ppt/slideMasters/_rels/slideMaster1.xml.rels',rels([('rId1',office_rel('slideLayout'),'../slideLayouts/slideLayout1.xml'),('rId2',office_rel('theme'),'../theme/theme1.xml')]))
    z.writestr('ppt/slideLayouts/slideLayout1.xml',layout)
    z.writestr('ppt/slideLayouts/_rels/slideLayout1.xml.rels',rels([('rId1',office_rel('slideMaster'),'../slideMasters/slideMaster1.xml')]))
    z.writestr('ppt/theme/theme1.xml',theme)
    z.writestr('ppt/notesMasters/notesMaster1.xml',notes_master)
    z.writestr('ppt/notesMasters/_rels/notesMaster1.xml.rels',rels([('rId1',office_rel('theme'),'../theme/theme1.xml')]))
    for i,slide in enumerate(SLIDES,1):
        z.writestr(f'ppt/slides/slide{i}.xml',slide.xml())
        relations = [('rId1',office_rel('slideLayout'),'../slideLayouts/slideLayout1.xml'),('rId2',office_rel('notesSlide'),f'../notesSlides/notesSlide{i}.xml')]
        z.writestr(f'ppt/notesSlides/notesSlide{i}.xml',notes_content(slide))
        z.writestr(f'ppt/notesSlides/_rels/notesSlide{i}.xml.rels',rels([('rId1',office_rel('notesMaster'),'../notesMasters/notesMaster1.xml'),('rId2',office_rel('slide'),f'../slides/slide{i}.xml')]))
        if slide.media:
            z.write(slide.media, f'ppt/media/{slide.media.name}')
            relations.append(('rIdImage', office_rel('image'), f'../media/{slide.media.name}'))
        relations.extend((rid, office_rel('hyperlink'), url) for rid,url in slide.links)
        z.writestr(f'ppt/slides/_rels/slide{i}.xml.rels',rels(relations))

print(f'{OUT.name}: {len(SLIDES)} editable slides')
