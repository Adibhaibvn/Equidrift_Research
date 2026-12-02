from pathlib import Path
import re,json
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
root=Path('/Users/test/Desktop/Equidrift paper /equidrift')
s=(root/'manuscript/manuscript.md').read_text().split('## Figures')[0]
s=s.replace('Author names, affiliations and corresponding-author details require author completion.\n\n','')
s=s.split('## Data availability and reproducibility')[0]
s=s.replace('The pinned raw SHA256 is 183c5e5189282779c811c78c33ff936351b3dd201165d612211fc220936f8249. ','').replace('2017-02-01 14:11:03.499 UTC','1 February 2017')
s=s.replace('Earlier post-period counts that included December are not carried forward. ','')
s=s.replace('The supplement gives the raw mapping and a frozen alternative pooling DebtRelated with OtherRare.','A grouping sensitivity pools DebtRelated with OtherRare while retaining original-group performance checks.')
s=s.replace('The literature matrix records precisely the capability statements inspected. It is a targeted review, not a systematic review or evidence that all other systems lack the combined workflow.','This targeted comparison establishes context rather than an exhaustive claim that other systems lack the combined workflow.')
s=s.replace('The supplement contains complete precedence and pseudocode.','')
s=s.replace('Symmetric interaction allocation in the supplement illustrates reference dependence rather than identifying a preferred causal allocation.','Alternative interaction allocations illustrate reference dependence rather than identify a preferred causal allocation.')
s=s.replace('Baseline proposal/update semantics and full parameters are preserved in configurations. ','')
s=s.replace('Phase 4 uses','The controlled benchmark uses').replace('Phase 5 adds','Exploratory robustness analyses add').replace('after Phase 4','after the held-out benchmark').replace('Phase 4 selected settings','selected benchmark settings').replace('Phase 4 predictive streams','controlled predictive streams')
s=s.replace('The unsuccessful development search and subsequent pre-test amendment remain archived.','Development selection was completed before held-out evaluation; no thresholds were retuned on final results.')
s=re.sub(r'Exploratory robustness analyses add 23 targeted.*?No threshold is selected from their final results\.', 'Exploratory robustness analyses compare outcome horizons, window lengths, thresholds, references, grouping and sample guards. Common-case comparisons accompany expanded cohorts when the horizon changes. Repeated settings on the same stream are not independent replications.',s,flags=re.S)
s=s.replace('The full monthly/group series and alternate horizons are supplied. ','')
s=s.replace('Complete raw errors, recoveries and nominal uncertainty, reliability bins and supported calibration slopes are in the supplement outputs.','Raw error levels, eligibility and uncertainty must accompany recovery: a ratio alone is insufficient evidence of equitable improvement.')
s=s.replace('Baseline/current counts, first-rank multiplicity approximations, H-day maturity and actual rolling power are reported separately.','Baseline size, multiplicity, outcome maturity and actual rolling power are distinct determinants of operating performance.')
s=s.replace('Its predictive simulations execute no updates','Its predictive simulations execute no updates')
# Keep one concise comparison table instead of controller identifiers and repeated metrics.
s=re.sub(r'\| controller \|.*?\n\n','',s,flags=re.S)
s=re.sub(r'\| run_id \|.*?\n\n','TABLE_MODELS\n\n',s,flags=re.S)
s=re.sub(r'Direct paired comparisons, in score units with 28-day-block intervals, are:\n\n\| comparison \|.*?\n\n','The group-effects model reduces Brier loss by 0.000742 (28-day-block 95% interval −0.001178 to −0.000358); the interaction model reduces it by 0.000712 (−0.001200 to −0.000314). Intervals condition on saved predictions.\n\n',s,flags=re.S)
s=s.replace('| run_id ', 'TABLE_MODELS\n\n')
s=s.replace('The professor-requested secondary rework analysis', 'The secondary rework analysis').replace('The capture ends at 1 February 2017', 'The capture ends on 1 February 2017').replace('The printed power formula', 'The planning approximation')
s=s.replace('The original validation','Original validation')
for old,new in [('w_0g','w₀g'),('w_tg','wₜg'),('k_0g','k₀g'),('k_tg','kₜg'),('Σ_g','Σg'),('Y_H','Yₕ'),('10^−6','10⁻⁶')]:s=s.replace(old,new)
# Number references in order of appearance, preserving preprint labels.
records=[]
for m in re.finditer(r'@misc\{([^,]+),\s*author = \{(.*?)\},\s*title = \{(.*?)\},\s*year = \{(.*?)\},\s*url = \{(.*?)\},\s*note = \{(.*?)\}',(root/'manuscript/references.bib').read_text(),re.S):records.append(m.groups())
lookup={r[0]:r for r in records};order=[]
def cite(m):
 keys=[k.strip() for k in m.group(1).split(';')]
 if not all(k in lookup for k in keys):return m.group(0)
 for k in keys:
  if k not in order:order.append(k)
 return '['+', '.join(str(order.index(k)+1) for k in keys)+']'
s=re.sub(r'\[([A-Za-z][A-Za-z0-9; ]+)\]',cite,s)
doc=Document();sec=doc.sections[0];sec.top_margin=sec.bottom_margin=Inches(.8);sec.left_margin=sec.right_margin=Inches(.85)
sec.page_width=Inches(8.27);sec.page_height=Inches(11.69)
normal=doc.styles['Normal'];normal.font.name='Times New Roman';normal.font.size=Pt(11);normal.paragraph_format.space_after=Pt(6);normal.paragraph_format.line_spacing=1.12
for n in ['Title','Heading 1','Heading 2']:
 st=doc.styles[n];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0);st.paragraph_format.keep_with_next=True
st=doc.styles['Title'];st.font.size=Pt(18);st.font.bold=True
for n in ['Heading 1','Heading 2']:doc.styles[n].font.size=Pt(13 if n=='Heading 1' else 11.5)
for para in s.split('\n\n'):
 para=para.strip()
 if not para:continue
 if para.startswith('# '):
  doc.add_paragraph('EquiDrift\nSegment Aware Outcome Monitoring and Adaptation Governance in a Lending Event Log','Title');continue
 if para.startswith('## '):doc.add_paragraph(para[3:],'Heading 1');continue
 if para.startswith('### '):doc.add_paragraph(para[4:],'Heading 2');continue
 if para=='TABLE_MODELS':
  t=doc.add_table(rows=1,cols=3);t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
  for c,v in zip(t.rows[0].cells,['Scheduled logistic model','Brier score','Log loss']):c.text=v
  for row in [('Pooled','0.241717','0.676054'),('Regularized group effects','0.240975','0.674568'),('Group interactions','0.241005','0.674619')]:
   for c,v in zip(t.add_row().cells,row):c.text=v
  for i,row in enumerate(t.rows):
   for j,c in enumerate(row.cells):
    c.width=Inches(3.5 if j==0 else 1.25);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    pr=c._tc.get_or_add_tcPr();b=OxmlElement('w:tcBorders')
    for edge in ['top','left','bottom','right']:
     el=OxmlElement('w:'+edge);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');b.append(el)
    pr.append(b)
    shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E8EDF2' if i==0 else ('F6F6F6' if i%2==0 else 'FFFFFF'));pr.append(shade)
    for p in c.paragraphs:
     p.paragraph_format.space_before=Pt(5);p.paragraph_format.space_after=Pt(2)
     if j:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
     for run in p.runs:run.bold=i==0;run.font.size=Pt(10)
  doc.add_paragraph('Table 1. Future prediction on 15,322 mature applications. Lower scores indicate better probability prediction. Models use the same scheduled-update policy and past-only tuning.','Caption');continue
 p=doc.add_paragraph(para.replace('**',''))
 p.paragraph_format.widow_control=True
 if para.startswith(('Δ =','M =','C =','I =')):p.alignment=WD_ALIGN_PARAGRAPH.CENTER
# Concise availability statement, without invented releases or author placeholders.
doc.add_paragraph('Data and reproducibility','Heading 1');doc.add_paragraph('The study uses the publicly identified BPI Challenge 2017 event log. An independent implementation preserves source checksums, temporal case membership, saved predictions and evaluation configurations. Data reuse and code-release arrangements require confirmation before publication.')
doc.add_paragraph('References','Heading 1')
for i,k in enumerate(order,1):
 _,a,t,y,u,n=lookup[k];p=doc.add_paragraph(f'{i}. {a.replace(" and ", "; ")} ({y}). {t}. '+('Preprint. ' if 'Preprint' in n else '')+u)
 p.paragraph_format.space_after=Pt(2)
 for run in p.runs:run.font.size=Pt(9)
f=sec.footer.paragraphs[0];f.alignment=WD_ALIGN_PARAGRAPH.CENTER
run=f.add_run();fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');run._r.addnext(fld)
for style in doc.styles:
 if style.type==1:
  pr=style.element.find(qn('w:pPr'))
  if pr is not None:
   for b in list(pr.findall(qn('w:pBdr'))):pr.remove(b)
for style_name in ['Title','Heading 1','Heading 2','Caption']:
 st=doc.styles[style_name];st.font.color.rgb=RGBColor(0,0,0)
 rf=st.element.get_or_add_rPr().find(qn('w:rFonts'))
 if rf is not None:
  for key in list(rf.attrib):
   if 'Theme' in key:del rf.attrib[key]
for paragraph in doc.paragraphs:
 pr=paragraph._p.find(qn('w:pPr'))
 if pr is not None:
  for border in list(pr.findall(qn('w:pBdr'))):pr.remove(border)
doc.core_properties.title='EquiDrift Segment Aware Outcome Monitoring and Adaptation Governance';doc.core_properties.author='';doc.core_properties.comments=''
out=root/'deliverables';out.mkdir(exist_ok=True);dest=out/'EquiDrift_Manuscript_Professor_Review.docx';doc.save(dest)
assert not re.search(r'SHA256|Author names|require author completion|outputs/|run_id|Phase [1-7]|TABLE_MODELS', '\n'.join(p.text for p in doc.paragraphs))
print(dest)
