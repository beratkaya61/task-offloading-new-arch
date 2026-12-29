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
from pathlib import Path

# Narration is the single source for tables and slide titles.
HERE = Path(__file__).resolve().parent
NARRATION = HERE / "BENIM_AGZIMDAN_TEZ_ANLATIMI.md"
WIDTHS = {
    "Problem": [2.15,5.05,5.0],
    "Araştırma sorusu": [2.6,5.2,4.4],
    "Related work": [2.4,4.9,4.9],
    "Experiment design": [3.3,8.9],
    "Curriculum Learning": [2.15,4.20,4.35,1.50],
    "Curriculum results": [1.15,1.45,2.00,1.90,1.90,1.90,1.90],
    "DRL algorithms": [2.70,4.75,4.75],
    "Training variants": [3.45,5.15,3.60],
    "PPO training results": [2.70,3.20,3.15,3.15],
    "DQN training results": [2.70,3.20,3.15,3.15],
    "Validation comparison": [3.70,2.125,2.125,2.125,2.125],
    "Preview results": [3.10,2.00,1.80,1.75,1.75,1.80],
    "Semantic extraction": [5.85,3.25,3.10],
    "Scheduling results": [3.4,2.5,2.1,2.1,2.1],
    "Hard scenario results": [3.10,2.05,2.00,1.65,1.70,1.70],
    "Verification": [4.0,3.2,2.5,2.5],
    "Training strategy": [3.55,2.10,2.25,2.15,2.15],
    "Araştırma planı": [3.5,8.7],
    "Danışman görüşmesi": [3.2,9.0],
    "Hardware-informed simulation parameters": [3.3,2.97,2.97,2.96],
    "State, action and reward": [2.7,9.5],
    "Literature-based improvements": [4.2,8.0],
    "İlk CPU tahsisi deneyinde ne öğrendim?": [4.7,2.5,2.5,2.5],
    "Koşullu izin mekanizmasının ilk sonuçları": [4.1,2.7,2.7,2.7],
    "Task list: 29 Aralık ilerleme durumu": [4.1,8.1],
}
SOURCES = {
    "Related work": "Numaralı kaynaklar ve tam künyeler sunumun ekinde · 29.12.2026",
    "Simulation topology": "hardware_network_100_dev/manifest.json · hardware_informed_v1",
    "Experiment design": "hardware_network_100_dev/manifest.json",
    "Curriculum Learning": "Bengio et al. [10], 2009 · run_workflow_rl_comparison.py",
    "Curriculum results": "hardware_network_100_stage_dev / stage_control · stage_comparison_0.json",
    "DRL algorithms": "Schulman et al. [8] · van Hasselt et al. [9] · Huang & Ontañón [11]",
    "Training variants": "Curriculum Learning [10] · Prioritized Level Replay [15] · experiment manifests",
    "PPO training results": "checkpoint histories · 5 matched training seeds · 29.12.2026",
    "DQN training results": "checkpoint histories · 5 matched training seeds · 29.12.2026",
    "Validation comparison": "42 validation scenarios · aynı 4.200 görev · eğitim sonu ölçümü",
    "Preview results": "hardware_network_100_plr_preview/variant_comparison.csv · 29.12.2026",
    "Semantic extraction": "qwen_workflow_v4_development_eval/results.json",
    "Scheduling results": "hardware_network_100_dev/results.json · 378 scenarios",
    "Workload analysis": "hardware_network_100_dev/results.json · post-hoc subgroup",
    "Hard scenario results": "hardware_network_100_dev/results.json · 5 training seeds · post-hoc subgroup",
    "Verification": "hardware_network_100_dev/results.json · verification subgroup",
    "Training strategy": "hardware_network_100_dev ve hardware_network_100_hard_pilot/results.json",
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
    s=Slide(title,label.upper(),SOURCES.get(label,"Tez ilerleme görüşmesi · 29.12.2026"))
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
        s.table(.55,1.74,WIDTHS[label],rows,1.05,16)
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
        elif label=="Validation comparison":
            s.text(.62,5.78,12.0,.43,"4.200 görevli ön benchmark tamamlandı • 37.800 görevli tam benchmark sırada",17,TEAL,True)
        elif label=="Semantic extraction":
            s.text(.62,5.82,12.0,.43,"Aynı development metinlerinde: Qwen v3 %36,23 → Qwen v4 %80,68",17,TEAL,True)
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
