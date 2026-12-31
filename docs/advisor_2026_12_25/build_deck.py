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
        self.jumps = []
        self.n = 1
        self.rect(0, 0, 13.333, 7.5, BG)
        self.rect(0, 0, 13.333, .115, TEAL)
        self.text(.5, .23, 10.9, .34, label, 11, TEAL, True)
        if len(SLIDES)>1:
            self.text(11.45,.23,1.36,.34,"İçindekiler",12,TEAL,True,"r")
            self.jump(2)
        self.text(.5, .66, 12.3, .78, title, 26 if len(title)<64 else 23, NAVY, True)
        self.rect(.5, 7.05, 12.33, .015, 'C9D4DB')
        self.text(.5, 7.12, 11.7, .27, source or '25.12.2026  /  Son ölçüm: 02.12.2026', 9, GRAY)
        self.text(12.15, 7.10, .68, .30, str(len(SLIDES)+1), 11, GRAY, True, 'r')
        SLIDES.append(self)

    def jump(self, target):
        rid = f"rIdJump{len(self.jumps)+1}"
        self.jumps.append((rid,target))
        self.shapes[-1]=self.shapes[-1].replace("</a:rPr>",f'<a:hlinkClick r:id="{rid}" action="ppaction://hlinksldjump"/></a:rPr>')

    def _shape(self, x, y, w, h, body, fill=None, line=None, rounded=False, preset=None):
        self.n += 1
        geometry = preset or ('roundRect' if rounded else 'rect')
        self.shapes.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{self.n}" name="Shape {self.n}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm><a:prstGeom prst="{geometry}"><a:avLst/></a:prstGeom>{color(fill) if fill else "<a:noFill/>"}<a:ln>{color(line) if line else "<a:noFill/>"}</a:ln></p:spPr>{body}</p:sp>')

    def arrow(self, x, y, width, height, fill, right=True):
        self._shape(x, y, width, height, "", fill, preset="rightArrow" if right else "leftArrow")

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
                bg = NAVY if i == 0 else ('F0F5F8' if i % 2 else 'E2EDF2')
                self.text(xx, y+i*row_h, widths[j]-.015, row_h-.016, val, size, WHITE if i == 0 else INK, i == 0 or j == 0, 'l' if j==0 else 'c', bg, .045)
                xx += widths[j]

    def footer(self, value):
        self.rect(.55,6.40,12.2,.55,"E3F3F1")
        self.text(.68,6.40,11.94,.55,value,14 if len(value)<112 else 12,TEAL,True)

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
    "MDP":[2.7,9.5],
    "Problem": [2.15,5.05,5.0],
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
    "Related work": "Tam künyeler ve bağlantılar  /  Ek D · 71–76",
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
    "Scale results": "hardware_network_scale_transfer/ · seed 0 ve 4 · ortak senaryolar",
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
    "Scale results": "CL TRANSFER · 2 SEED · KISMİ SONUÇLAR",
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
        f'<a:xfrm><a:off x="{emu(.61)}" y="{emu(1.50)}"/><a:ext cx="{emu(12.1)}" cy="{emu(4.84)}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
    )

CHAPTERS = [(int(start), int(end), name) for name, start, end in re.findall(
    r"(?m)^- \[(.+?)\]\(#bolum-\d+\) · (\d+)–(\d+)", NARRATION.read_text(encoding="utf-8-sig"))]
WIDTHS.update({
    "Motivation":[2.9,4.4,4.9], "Research path":[2.3,4.7,5.2],
    "Research gap":[5.2,7],
    "Resource example":[3.8,3.8,4.6], "Data design":[2.9,4.1,5.2],
    "Metrics":[3.1,9.1], "Pilot lesson":[4.4,3,2.4,2.4],
    "Final DRL":WIDTHS["Preview results"], "Final costs":WIDTHS["Preview results"],
    "Final semantics":[5.8,3,3.4], "Final integration":[3.3,2,1.8,2.55,2.55],
    "Permission evidence":[3.4,2.2,2.2,2.2,2.2], "Resource evidence":WIDTHS["Preview results"],
    "Conclusions":[4.1,8.1], "Limitations":[3.2,9], "Future Work":[3.5,5.6,3.1],
    "Discussion":[3.4,8.8], "Seed detail":[2.4,3.6,3.1,3.1],
    "Statistical detail":[5,1.7,1.7,1.7,2.1], "Ablation intervals":[3,1.9,2.7,1.9,2.7],
})
for key in ("Final DRL","Final groups","Seed detail","Statistical detail","Uncertainty"):
    SOURCES[key]="final_independent_12600 / drl_summary.json  ·  126 senaryo  ·  5 training seed"
for key in ("Final semantics","Final integration","Final costs"):
    SOURCES[key]="final_independent_12600 / integration_summary.json  ·  42 senaryo  ·  Qwen3-8B + QLoRA"
for key in ("Runtime ablation","Permission evidence","Resource evidence","Ablation intervals"):
    SOURCES[key]="final_independent_12600 / ablation / results_summary.json  ·  Maskable PPO + CL + HS + PLR"
SOURCES["Uncertainty"]="drl_summary.json ve integration_summary.json  ·  Paired bootstrap  ·  20.000 tekrar"

def parse_sections():
    for part in re.split(r"(?m)^## ", NARRATION.read_text(encoding="utf-8-sig"))[1:]:
        title, content = part.split("\n",1)
        label, name = title.split(" | ",1)
        label = label.split(" · ",1)[-1]
        content = content.split('<a id="bolum-')[0].strip()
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

    for j,source in enumerate(("Integration pilot","Matched end-to-end")):
        col=3 if not j else 1
        check_row(tables["Pilot lesson"][j],[number(row[col]) for row in tables[source][:2]],offset=2)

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
    final = Path("final_independent_12600")
    drl = read(final/"drl_summary.json")
    integration = read(final/"integration_summary.json")
    ablation = read(final/"ablation/results_summary.json")
    if integration["data_sha256"] != ablation["data_sha256"]:
        raise ValueError("Ablation and integration task sets differ")
    def scores(record):
        return [record[k] for k in ("success","hard_success","energy_mj","latency_ms","violation")]

    from math import comb
    series = {}
    for i,key in enumerate(("greedy","ppo","dqn_hs","dqn_per")):
        method = drl["methods"][key]
        main = method["full"]
        check_row(tables["Final DRL"][i],scores(main))
        folder = "drl_per" if key=="dqn_per" else "drl_main"
        runs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(
            (root/final/folder).glob(key.split("_")[0]+"_seed*.json"))]
        if len(runs)!=(1 if not i else 5) or any(len(run)!=126 for run in runs):
            raise ValueError(f"Incomplete independent benchmark: {key}")
        series[key] = {}
        other = []
        for j,run in enumerate(runs):
            if i: check(tables["Seed detail"][j][i],aggregate(run)[0])
            for r in run:
                idx = r["scenario_seed"]
                series[key][idx] = series[key].get(idx,0)+r["successes"]*(1 if i else 5)
                if not (r["deadline_factor"]<=1.4 and r["offered_load"]>=2.5): other.append(r)
        check_row(tables["Final groups"][i],[main["hard_success"],aggregate(other)[0]])
        ref,raw,valid = [integration["conditions"][k][key] for k in ("reference","raw","validated")]
        check_row(tables["Final integration"][i],[ref["success"],raw["success"],valid["success"],valid["success"]-raw["success"]])
        check_row(tables["Final costs"][i],scores(valid))

    def interval(row, records):
        for j,d in enumerate(records):
            check(row[1+2*j],d["difference_pp"])
            for value,n in zip(row[2+2*j].split(" … "),d["bootstrap_95_ci"],strict=True): check(value,n)
    p_values=[]
    for i,key in enumerate(("greedy","dqn_hs","dqn_per")):
        interval(tables["Uncertainty"][i],[x["paired_bootstrap"][key]["overall"] for x in (drl,integration)])
        delta=[v-series[key][k] for k,v in series["ppo"].items()]
        win,loss= sum(d>0 for d in delta),sum(d<0 for d in delta)
        n=win+loss
        row=tables["Statistical detail"][i]
        check_row(row[:4],[win,loss,len(delta)-n])
        p_values.append((2*sum(comb(n,j) for j in range(min(win,loss)+1))/2**n,i))
    adjusted=0
    for j,(p,i) in enumerate(sorted(p_values)):
        adjusted=max(adjusted,min(1,(3-j)*p))
        check(tables["Statistical detail"][i][-1],adjusted)

    sem=read(final/"qwen_validated/results.json")
    for j,prefix in enumerate(("raw","validated"),1):
        exact=sem["raw_metrics" if j==1 else "metrics"]["exact_contract"]
        rows=tables["Final semantics"]
        check(rows[0][j],100*exact["accuracy"])
        check(rows[1][j],exact["correct"])
        for k,key in enumerate(("base_tiers_overgrant","verified_tiers_overgrant","stage_mismatch","verified_tiers_undergrant"),2):
            check(rows[k][j],sem[prefix+"_failures"].get(key,0))
    variants={k:r["overall"] for k,r in ablation["variants"].items()}
    for i,key in enumerate(("fixed_cpu","strict_permission","loose_permission","no_wait")):
        vals=ablation["paired_bootstrap"][key]
        interval(tables["Ablation intervals"][i],[vals["overall"],vals["hard"]])
        check_row(tables["Runtime ablation"][i],[variants[key]["success"],variants["full"]["success"],vals["overall"]["difference_pp"]])
    check_row(tables["Runtime ablation"][-1],list(map(number,tables["Final integration"][1][2:])))
    for i,key in enumerate(("strict_permission","loose_permission","full")):
        check_row(tables["Permission evidence"][i],[variants[key][k] for k in ("success","violation","energy_mj","latency_ms")])
    for i,key in enumerate(("fixed_cpu","no_wait","full")): check_row(tables["Resource evidence"][i],scores(variants[key]))
    print("Verified the quantitative experiment tables against source records.")


if "--verify-results" in sys.argv or "--verify-only" in sys.argv:
    verify_results()
    if "--verify-only" in sys.argv:
        sys.exit(0)


LAYER_COLORS = {"Semantic Layer":TEAL, "Control Layer":NAVY, "Execution Layer":"A05222"}
SOURCES.update({
    "Pilot lesson":"qwen_drl_pipeline_validated_dev  ·  qwen_matched_4200_pipeline_validated  /  Development",
    "Semantic Layer":"Qwen3-8B [7]  /  semantic/workflow_contract.py  ·  semantic/permission_validator.py",
    "Control Layer":"Maskable PPO [8, 11]  ·  Double DQN [9]  /  env/workflow.py",
    "Execution Layer":"sim/workflow.py  ·  env/workflow.py  /  Simüle edilmiş örnek",
    "Event sequence":"Temsili kamera senaryosu  /  Transform → Verify → Compute  ·  500 ms",
})


def layer_flow(slide, label, rows):
    """Use the same layer colours, stage order and example across the three views."""
    tone = LAYER_COLORS[label]
    for j, layer in enumerate(LAYER_COLORS):
        active = layer == label
        slide.text(.55+4.08*j,1.51,4.04,.49,layer,16,
                   WHITE if active else GRAY,True,"c",tone if active else "EAF0F3")
    for j,(stage,role,example) in enumerate(rows[1:4]):
        x=.55+4.2*j
        slide.rect(x,2.26,3.8,3.05,"F1F5F7")
        slide.rect(x,2.26,3.8,.055,tone)
        slide.text(x+.12,2.4,3.56,.44,stage,18,tone,True,"c")
        slide.text(x+.16,2.94,3.48,1.1,role,15,INK,False,"c")
        slide.rect(x+.18,4.14,3.44,.015,"C6D4DD")
        slide.text(x+.12,4.21,3.56,.99,example,14,tone,True,"c")
        if j<2:
            slide.arrow(x+3.85,3.65,.30,.20,tone)
    heading,first,second = rows[4]
    slide.text(.55,5.51,2.54,.65,heading,14,WHITE,True,"c",tone)
    slide.text(3.09,5.51,4.00,.65,first,14,INK,True,"c","E6EEF2")
    slide.text(7.10,5.51,5.65,.65,second,14,INK,False,"c","E6EEF2")


def event_sequence(slide,rows):
    """A time-ordered swimlane diagram. One marker per event on the active layer."""
    centers = {name:1.43+1.92*j for j,name in enumerate(LAYER_COLORS)}
    for name,x in centers.items():
        slide.text(x-.88,1.56,1.80,.50,name,14,WHITE,True,"c",LAYER_COLORS[name])
        slide.rect(x-.01,2.06,.02,4.06,"CFDCE2")
    slide.text(6.25,1.56,6.5,.50,"Kamera görevi  /  500 ms",16,NAVY,True)
    previous = None
    for j,(step,layer,action,observation) in enumerate(rows[1:]):
        x,y=centers[layer],2.43+.675*j
        if previous is not None:
            slide.rect(previous-.016,y-.48,.032,.49,"849DAC")
            if previous!=x:
                right=x>previous
                start = previous if right else x+.44
                slide.rect(start,y-.015,abs(previous-x)-.44,.03,"849DAC")
                slide.arrow(x-.48 if right else x+.22,y-.083,.26,.166,LAYER_COLORS[layer],right)
        slide.text(x-.20,y-.20,.40,.40,step,16,WHITE,True,"c",LAYER_COLORS[layer],margin=0)
        slide.text(6.25,y-.325,6.48,.30,action,16,LAYER_COLORS[layer],True)
        slide.text(6.25,y-.012,6.48,.32,observation,14,INK)
        previous=x


def plot_results(slide,label,rows):
    """Use a shared scale within each panel. Draw lines and marks as editable shapes."""
    def number(v):
        return float(v.replace("−","-").replace(",","."))
    if label=="Uncertainty":
        slide.text(.6,1.55,12,.5,"PPO’nun başarı farkı ve %95 güven aralığı  ·  yüzde puan",17,GRAY)
        for j,heading in enumerate(("12.600 görev  /  Reference","4.200 görev  /  Qwen + Validator")):
            x=3.6+4.7*j
            slide.text(x,2.2,4.35,.42,heading,15,NAVY,True,"c")
            zero=x+1.52

            for k,row in enumerate(rows[1:]):
                y=3.06+k*.94
                if not j: slide.text(.56,y-.16,3,.4,row[0],16,NAVY,True)
                slide.rect(zero,y-.17,.02,.33,"99AAB5")
                point=number(row[1+j*2])
                low,high=map(number,row[2+j*2].split(" … "))
                tone=TEAL if low>0 else "456582"
                slide.rect(zero+low*.33,y,(high-low)*.33,.045,tone)
                slide.rect(zero+point*.33-.08,y-.06,.16,.16,tone)
                slide.text(x,y+.1,4.35,.36,row[1+j*2]+"   ["+row[2+j*2]+"]",14,tone,True,"c")
        slide.text(.6,5.82,12,.35,"Dikey çizgi eşit başarıyı gösteriyor. Sıfırı kapsayan aralıklarda üstünlük belirsiz.",15,GRAY)
    elif label=="Runtime ablation":
        for x,w,title in ((.55,4.35,rows[0][0]),(4.95,1.55,rows[0][1]),(6.5,1.55,rows[0][2]),(8.35,4.2,"Başarı farkı  ·  yüzde puan")):
            slide.text(x,1.7,w,.55,title,15,NAVY,True)
        for j,row in enumerate(rows[1:]):
            y=2.4+j*.77
            for x,w,v in ((.55,4.35,row[0]),(4.95,1.55,row[1]),(6.5,1.55,row[2])):
                slide.text(x,y,w,.48,v,16,INK,True)
            length=number(row[-1])*.25
            slide.rect(8.35,y+.09,length,.29,TEAL if j!=4 else "456582")
            slide.text(8.47+length,y,1.12,.48,row[-1],16,NAVY,True)
    else:
        for j in range(2):
            x=3.6+j*4.66
            slide.text(x,1.75,4.3,.5,rows[0][j+1],17,NAVY,True)
            for k,row in enumerate(rows[1:]):
                y=2.56+k*.86
                if not j: slide.text(.55,y,3,.48,row[0],16,NAVY,True)
                slide.rect(x,y+.06,3.26,.36,"E8EFF3")
                slide.rect(x,y+.06,number(row[j+1])*.0326,.36,["879BA7",TEAL,"335D84","607F9E"][k])
                slide.text(x+3.3,y,1,.48,row[j+1],16,NAVY,True,"r")
        slide.text(.55,5.92,12,.35,"Ortak eksen 0–100%   /   2.700 zor görev   /   9.900 diğer görev",14,GRAY)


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
    chapter=next(name for start,end,name in CHAPTERS if start<=i+1<=end)
    s=Slide(title,chapter.replace("i","İ").upper()+("   /   "+scope if scope else ""),SOURCES.get(label,"Yüksek lisans tezi   /   31 Aralık 2026"))
    s.notes=re.sub(r"\[([^\]]+)\]\([^)]+\)",r"\1",notes)
    s.links=[]
    s.media=None
    if i==0:
        s.text(.75,1.75,11.9,2.75,lines[0],33,NAVY,True)
        s.rect(.75,4.8,11.9,.025,TEAL)
        s.text(.75,5.02,11.85,1.02,takeaway,24,TEAL,True)
        s.text(.75,6.30,11.85,.4,"Mobile Edge Computing | Semantic-aware Task Offloading | Dynamic CPU Allocation",15,GRAY)
    elif label=="Navigation":
        for j,(start,end,name) in enumerate(CHAPTERS):
            x,y=.55+6.2*(j//6),1.60+.78*(j%6)
            s.text(x,y,1.0,.68,f"{start}–{end}",14,WHITE,True,"c",NAVY if name.startswith("Ek ") else TEAL)
            s.jump(start)
            s.text(x+1.01,y,5.0,.68,"  "+name,17,NAVY,True,"l","EFF5F7")
            s.jump(start)
        s.footer(takeaway)
    elif label in LAYER_COLORS:
        layer_flow(s,label,rows)
        s.footer(takeaway)
    elif label=="Event sequence":
        event_sequence(s,rows)
        s.footer(takeaway)
    elif label in ("System design","Simulation topology"):
        picture(s,"mec_semantik_mimari.png" if label=="System design" else "mec_topoloji_50_5_1.png")
        s.footer(takeaway)
    elif label in ("Final groups","Runtime ablation","Uncertainty"):
        plot_results(s,label,rows)
        s.footer(takeaway)
    elif label=="Workload analysis":
        chart(s,rows)
        s.footer(takeaway)
    elif label=="Curriculum Learning":
        s.text(.55,1.62,12.2,.65,lines[0],19,TEAL,True)
        s.table(.55,2.42,WIDTHS[label],rows,.94,15)
        s.footer(takeaway)
    elif label=="Curriculum results":
        s.table(.55,1.74,WIDTHS[label],rows,.80,14)
        s.text(.62,5.14,12.0,.42,"PPO: ilk aşamada +31,24 puan, eğitim sonunda −0,02 puan",19,NAVY,True)
        s.text(.62,5.65,12.0,.42,"DQN: eğitim sonunda −5,36 puan",18,GRAY)
        s.footer(takeaway)
    elif label=="DRL algorithms":
        s.table(.55,1.74,WIDTHS[label],rows,1.20,17)
        s.footer(takeaway)
    elif label=="Training variants":
        s.table(.55,1.70,WIDTHS[label],rows,.77,14)
        s.footer(takeaway)
    elif label=="Training ablation":
        display = [rows[0]] + [[row[0]] + [cell.replace(" (Δ ", "\nΔ ").rstrip(")") for cell in row[1:]] for row in rows[1:]]
        s.table(.55,1.62,WIDTHS[label],display,.63,13)
        s.text(.62,6.05,12.0,.30,"Energy Greedy + Wait: %70,40 başarı · %36,22 zor görev · 85,01 mJ · 186,61 ms",12,GRAY)
        s.footer(takeaway)
    elif rows:
        widths=WIDTHS.get(label,WIDTHS.get(title))
        if label=="Problem":
            s.text(.55,1.54,12.18,.71,lines[0],17,TEAL,True)
            s.table(.55,2.35,widths,rows,3.90/len(rows),15)
        else:
            count=len(rows)
            height=min(1.08, (3.96 if label in METHOD_LINKS or label in ("Semantic extraction","Contract validation") else 3.22 if label=="Experiment design" else 4.54)/count)
            size=16 if count<=5 else 15
            if label in ("Preview results","Evaluation sets"):
                size=13
            if label=="Related work":
                height=1.05
                size=17
            s.table(.55,1.70,widths,rows,height,size)
        if label=="Pilot lesson":
            s.text(.58,5.13,12.1,.8,"İkinci deneyde her metne, simülatördeki görevin kendi süre sınırını ve izinlerini ekledim.",17,NAVY,True)
        elif label=="Experiment design":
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
        relations.extend((rid,office_rel("slide"),f"slide{target}.xml") for rid,target in slide.jumps)
        relations.extend((rid, office_rel('hyperlink'), url) for rid,url in slide.links)
        z.writestr(f'ppt/slides/_rels/slide{i}.xml.rels',rels(relations))

print(f'{OUT.name}: {len(SLIDES)} editable slides')
