from pathlib import Path
import re,json
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
root=Path(__file__).resolve().parents[1]
s=(root/'manuscript/manuscript.md').read_text().split('## Figures')[0]
s=s.split('## Author declarations')[0]
s=s.replace('Author names, affiliations and corresponding-author details require author completion.\n\n','')
s=re.sub(r'The pinned raw SHA256 is [a-f0-9]+\. ','',s)
s=s.replace('The capture ends at 2017-02-01 14:11:03.499 UTC.','The capture ends on 1 February 2017; timestamps are interpreted in UTC.')
s=s.replace('The professor-requested secondary rework analysis','The secondary rework analysis').replace('The printed power formula','The equal-arm planning approximation')
s=s.replace('Phase 4 uses','The controlled benchmark uses').replace('Phase 5 adds','Exploratory robustness analyses add').replace('after Phase 4','after the controlled benchmark').replace('Phase 4 selected settings','selected benchmark settings').replace('Phase 4 predictive streams','controlled predictive streams')
s=s.replace('Phase 7 packaging','release packaging')
s=s.replace('The unsuccessful development search and subsequent pre-test amendment remain archived.','An unsuccessful development search was expanded before held-out evaluation; no settings were retuned on final test results.')
s=s.replace('The supplement gives the raw mapping and a frozen alternative pooling DebtRelated with OtherRare.','The operational mapping appears in Table I. An alternate grouping pools DebtRelated with OtherRare while retaining original-group performance checks.')
s=s.replace('The supplement contains complete precedence and pseudocode.','Algorithm 1 summarises the implemented decision order.')
s=s.replace('Earlier post-period counts that included December are not carried forward. ','').replace('Symmetric interaction allocation in the supplement illustrates reference dependence rather than identifying a preferred causal allocation.','Alternative interaction allocations illustrate reference dependence rather than identify a preferred causal allocation.')
s=s.replace('The literature matrix records precisely the capability statements inspected. It is a targeted review, not a systematic review or evidence that all other systems lack the combined workflow.','This targeted literature comparison motivates a bounded implementation question; it does not establish that all other systems lack the combined capabilities.')
s=s.replace('Complete raw errors, recoveries and nominal uncertainty, reliability bins and supported calibration slopes are in the supplement outputs.','Raw errors, recoveries, eligibility, reliability bins and supported calibration slopes accompany the analysis. These exploratory quantities must be interpreted together rather than as standalone evidence of equity.')
s=s.replace('Original authors\' analysis code was unavailable; this is an independent implementation. Public code-release location and licensing require author confirmation and release packaging. There is no claimed repository DOI or completed independent replication.','This is an independent implementation; the original analysis code was unavailable. Public code-release and licensing arrangements remain to be finalised. No independent external replication is claimed.')
# Tables are reconstructed from the frozen numerical outputs; opaque run IDs never enter the Word document.
s=re.sub(r'(?m)^\| controller \|.*?\n\n','NULL_TABLE\n\n',s,flags=re.S)
s=re.sub(r'(?m)^\| run_id \|.*?\n\n','MODEL_TABLE\n\n',s,flags=re.S)
s=re.sub(r'(?m)^\| comparison \|.*?\n\n','CONTRAST_TABLE\n\n',s,flags=re.S)
# Avoid the regular-expression end-of-paragraph artefact introduced by a previously edited source.
s=s.replace('| run_id ','MODEL_TABLE\n\n')
# Reference numbering follows first citation, as in IEEE numeric citation style.
refs={}
for m in re.finditer(r'@misc\{([^,]+),\s*author = \{(.*?)\},\s*title = \{(.*?)\},\s*year = \{(.*?)\},\s*url = \{(.*?)\},\s*note = \{(.*?)\}',(root/'manuscript/references.bib').read_text(),re.S):refs[m[1]]=m.groups()[1:]
order=[]
def citation(m):
 keys=[x.strip() for x in m[1].split(';')]
 if not all(k in refs for k in keys):return m[0]
 for k in keys:
  if k not in order:order.append(k)
 return '['+'], ['.join(str(order.index(k)+1) for k in keys)+']'
s=re.sub(r'\[([A-Za-z][A-Za-z0-9; ]+)\]',citation,s)
doc=Document();sec=doc.sections[0]
sec.page_width=Inches(8.27);sec.page_height=Inches(11.69)
sec.top_margin=Inches(.75);sec.bottom_margin=Inches(.85);sec.left_margin=sec.right_margin=Inches(.65)
sec.header_distance=sec.footer_distance=Inches(.3)
for st in doc.styles:
 if st.type==1:
  st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
  rp=st.element.get_or_add_rPr();f=rp.find(qn('w:rFonts'))
  if f is not None:
   for key in list(f.attrib):
    if 'Theme' in key:del f.attrib[key]
  pp=st.element.find(qn('w:pPr'))
  if pp is not None:
   for b in list(pp.findall(qn('w:pBdr'))):pp.remove(b)
normal=doc.styles['Normal'];normal.font.size=Pt(10);normal.paragraph_format.line_spacing=1;normal.paragraph_format.space_after=Pt(3);normal.paragraph_format.first_line_indent=Inches(.12)
for name,size in [('Title',22),('Heading 1',10),('Heading 2',10),('Caption',8)]:
 st=doc.styles[name];st.font.size=Pt(size);st.paragraph_format.first_line_indent=0
 st.paragraph_format.space_before=Pt(7 if name.startswith('Heading') else 0);st.paragraph_format.space_after=Pt(4);st.paragraph_format.keep_with_next=name!='Caption'
doc.styles['Title'].font.bold=False;doc.styles['Title'].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
doc.styles['Heading 1'].font.bold=False;doc.styles['Heading 1'].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
doc.styles['Heading 2'].font.bold=False;doc.styles['Heading 2'].font.italic=True
for h in ['Heading 1','Heading 2']:doc.styles[h].paragraph_format.keep_with_next=True
# Full-width title and two-column research text.
doc.add_paragraph('EquiDrift: Segment-Aware Outcome Monitoring and Adaptation Governance in a Lending Event Log','Title')
body=doc.add_section(WD_SECTION_START.CONTINUOUS)
cols=body._sectPr.find(qn('w:cols'));cols.set(qn('w:num'),'2');cols.set(qn('w:space'),'240')
footer=body.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER;footer.paragraph_format.first_line_indent=0
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)

def para(text,boldlead=None,small=False):
 p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY;p.paragraph_format.widow_control=True
 if boldlead:
  p.paragraph_format.first_line_indent=0;p.add_run(boldlead).bold=True
  p.add_run(text)
 else:p.add_run(text)
 if small:
  for r in p.runs:r.font.size=Pt(8)
 return p

def table(caption,headers,rows,widths=None):
 p=doc.add_paragraph(caption,'Caption');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
 t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
 widths=widths or [3.36/len(headers)]*len(headers)
 for col,w in zip(t.columns,widths):col.width=Inches(w)
 for c,v in zip(t.rows[0].cells,headers):c.text=str(v)
 for values in rows:
  for c,v in zip(t.add_row().cells,values):c.text=str(v)
 for i,row in enumerate(t.rows):
  for j,c in enumerate(row.cells):
   c.width=Inches(widths[j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   pr=c._tc.get_or_add_tcPr();border=OxmlElement('w:tcBorders')
   for e in ['top','left','bottom','right']:
    el=OxmlElement('w:'+e);el.set(qn('w:val'),'single');el.set(qn('w:color'),'D9D9D9');el.set(qn('w:sz'),'4');border.append(el)
   pr.append(border);shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'EAEAEA' if i==0 else 'FFFFFF');pr.append(shade)
   for p in c.paragraphs:
    p.paragraph_format.first_line_indent=0;p.paragraph_format.space_before=Pt(2);p.paragraph_format.space_after=Pt(2)
    p.alignment=WD_ALIGN_PARAGRAPH.LEFT if j==0 else WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs:r.font.size=Pt(8);r.bold=i==0
  trpr=row._tr.get_or_add_trPr();cant=OxmlElement('w:cantSplit');trpr.append(cant)
 t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
 doc.add_paragraph().paragraph_format.space_after=0
 return t

def mathrun(text):
 r=OxmlElement('m:r');t=OxmlElement('m:t');t.text=text;r.append(t);return r

def mathparts(parent,text):
 pos=0
 for m in re.finditer(r'([wkYpeR])_\{([^}]+)\}',text):
  if m.start()>pos:parent.append(mathrun(text[pos:m.start()]))
  sub=OxmlElement('m:sSub');e=OxmlElement('m:e');e.append(mathrun(m[1]));sub.append(e);i=OxmlElement('m:sub');i.append(mathrun(m[2]));sub.append(i);parent.append(sub);pos=m.end()
 if pos<len(text):parent.append(mathrun(text[pos:]))

def equation(text,num,frac=None):
 p=doc.add_paragraph();p.paragraph_format.first_line_indent=0;p.paragraph_format.space_after=Pt(5);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 om=OxmlElement('m:oMath')
 if frac:
  mathparts(om,text);f=OxmlElement('m:f');n=OxmlElement('m:num');mathparts(n,frac[0]);d=OxmlElement('m:den');mathparts(d,frac[1]);f.append(n);f.append(d);om.append(f)
 else:mathparts(om,text)
 p._p.append(om);p.add_run(f'  ({num})').font.size=Pt(9)

def algorithm():
 table('ALGORITHM 1. RATIFIER DECISION PRECEDENCE',['No.','Decision rule'],[
 ('1','Reconstruct mature as-of evidence; block invalid timing or insufficient total support.'),
 ('2','Retain an open episode when no new material signal is supported; report coverage gaps.'),
 ('3','Preserve each supported subgroup signal independently of CSR; aggregate-only composition logging requires adequate support.'),
 ('4','Open or update the investigation; defer during cooldown measured from execution.'),
 ('5','Require current, mature and disjoint candidate evidence covering required groups.'),
 ('6','Reject observed harm or inadequate gain; keep missing/uncertain evidence unresolved.'),
 ('7','Queue passed candidates for explicit human ratification; rejection retains the incumbent.'),
 ('8','Acknowledge execution only for a current passed and ratified candidate; preserve rollback identity.')],[.40,2.96])

roman=['I','II','III','IV','V','VI','VII','VIII'];eq=0
for block in s.split('\n\n'):
 b=block.strip()
 if not b or b.startswith('# '):continue
 if b=='## Abstract':continue
 if b.startswith('Digital lending monitoring must'):
  para(b,boldlead='Abstract—');continue
 if b.startswith('Keywords:'):para(b.replace('Keywords: ','').replace(';',','),boldlead='Index Terms—');continue
 if b.startswith('## '):
  title=b[3:];m=re.match(r'(\d+) (.*)',title)
  if m:title=roman[int(m[1])-1]+'. '+m[2].upper()
  else:title=title.upper()
  doc.add_paragraph(title,'Heading 1');continue
 if b.startswith('### '):
  title=re.sub(r'^\d+\.(\d+) ',lambda m:chr(64+int(m[1]))+'. ',b[4:]);doc.add_paragraph(title,'Heading 2');continue
 if b.startswith(('Δ =','M =','C =','I =')):
  eq+=1;repl={'w_0g':'w_{0,g}','w_tg':'w_{t,g}','k_0g':'k_{0,g}','k_tg':'k_{t,g}','Σ_g':'∑g'}
  for old,new in repl.items():b=b.replace(old,new)
  equation(b.rstrip(',. '),eq);continue
 if b.startswith('Let w_0g'):
  para('Let w₀,g and wₜ,g denote reference/current group shares, and k₀,g and kₜ,g the corresponding fixed-horizon event rates. For disjoint arrival windows, the aggregate change and signed components are defined by (1)–(4).');continue
 if b=='NULL_TABLE':
  import csv
  rows=list(csv.DictReader((root/'outputs/phase4/null_summary.csv').open()))
  table('TABLE II. HELD-OUT NULL STREAMS WITH ANY ALARM',['Method','Alarm %','95% interval %'],[(r['controller'],f"{100*float(r['any_alarm_probability']):.2f}",f"{100*float(r['ci95_low']):.2f}–{100*float(r['ci95_high']):.2f}") for r in rows if r['controller'] not in ['B0','B1']],[.8,.8,1.76]);continue
 if b=='MODEL_TABLE':
  table('TABLE III. FUTURE PREDICTION SCORES',['Model / update','Brier','Log loss'],[
   ('Pooled / frozen','0.241715','0.676053'),('Pooled / scheduled','0.241717','0.676054'),('Group effects / frozen','0.241415','0.675425'),('Group effects / scheduled','0.240975','0.674568'),('Interactions / frozen','0.241588','0.675840'),('Interactions / scheduled','0.241005','0.674619')],[1.5,.9,.96]);continue
 if b=='CONTRAST_TABLE':
  para('Against scheduled pooled logistic, the paired Brier differences are −0.000742 for group effects (28-day-block 95% interval −0.001178 to −0.000358) and −0.000712 for interactions (−0.001200 to −0.000314). Both comparisons use the same 15,322 mature future applications.');continue
 b=b.replace('w_0g','w₀,g').replace('w_tg','wₜ,g').replace('k_0g','k₀,g').replace('k_tg','kₜ,g').replace('Σ_g','∑g').replace('Y_H','Yₕ').replace('10^−6','10⁻⁶')
 para(b)
 if b.startswith('Seven operational groups'):
  table('TABLE I. OPERATIONAL LOAN-PURPOSE SEGMENTATION',['Segment','Raw purposes'],[
   ('Car','Car'),('HomeImprove','Home improvement'),('Unspecified','Unknown; Not speficied; Other, see explanation'),('LoanTakeover','Existing loan takeover'),('DebtRelated','Remaining debt home; Extra spending limit; Tax payments'),('Leisure','Caravan / Camper; Motorcycle; Boat'),('OtherRare','Business goal; Debt restructuring')],[.9,2.46])
 if b.startswith('Then Δ=M+C+I'):
  equation('CSR = ',5,('|C|','|M| + |C| + |I|'))
  para('Cancellation example: with equal fixed shares and rates changing from (0.4, 0.6) to (0.5, 0.5), the two segment changes are +0.1 and −0.1. Their signed within component and aggregate change are zero, although each segment moves by ten percentage points. The noncancelling diagnostic is 0.1, and a zero-magnitude CSR remains undefined. With shares instead changing to (0.6, 0.4), the mix and interaction components are −0.02 and +0.02; CSR is zero despite the same opposing shifts. These are algebraic examples, not observations of bank policy.')
 if b.startswith('Passed candidates queue'):algorithm()
 if b.startswith('Controlled streams distinguish'):
  para('Each core stream has 420 arrival-days at a Poisson rate of 87 applications/day, capture at day 480 and change onset at day 210. Group shares are 0.295, 0.241, 0.206, 0.177, 0.052 and 0.029. Six simulated groups plus an absent OtherRare placeholder retain the declared testing family. Conditional changes are five percentage points unless explicitly varied. The opposing-change scenario offsets Car and HomeImprove effects in expectation; the rare-group scenario affects Leisure. The gradual scenario ramps for 30 days and returns to baseline at day 300.')
  para('An alert matches a known affected group only within onset+H to onset+150 days, with the upper boundary excluded and recurring episodes separated. Missed group episodes stay in recall denominators. Delay is measured from latent onset, so it includes outcome maturity. Detected-only delay summaries cannot substitute for detection-by-time and miss counts. Controllers share the same generated streams; paired uncertainty resamples independent streams, not overlapping windows.')
 if b.startswith('Macro absolute group residual'):
  para('For group g, calibration-in-the-large is mean(p−y), and its absolute value e_g is a limited mean-residual diagnostic. Macro error is the unweighted mean of e_g; case-weighted group error uses n_g/n weights. Neither equals the absolute aggregate residual in general. DDI is max_g(δ_g)−min_g(δ_g), where δ_g is the current-minus-reference outcome-rate change. DIR is the minimum current group rate divided by the maximum. DDI can equal zero under uniform deterioration; DIR is not risk-adjusted and is undefined with a zero denominator. These quantities do not certify demographic fairness.')
  equation('R_{g} = ',6,('e_{stale,g} − e_{updated,g}','e_{stale,g}'))
  para('The adaptation gap is aggregate recovery minus the minimum eligible group recovery on the explicitly eligible family. Full-family support and eligible-subset support are different estimands. Minimum-count group coverage is the fraction of declared groups with at least 30 cases in both comparison windows; case-weighted support can be high while a rare group remains uncovered.')
 if b.startswith('The equal-arm planning approximation'):
  para('In the planning calculation, n per arm equals [z(1−α/2)√(2p̄(1−p̄)) + z(power)√(p₀(1−p₀)+p₁(1−p₁))]²/(p₁−p₀)², where p̄=(p₀+p₁)/2. It assumes equal finite comparison arms. Using q/G is a conservative first-rank design choice, not the full BH step-up rule. Expected group capacity in a W-day window is λWπ_g. Thus running longer does not increase the sample inside a fixed-width rolling window, and collection-time arithmetic is not an end-to-end alarm guarantee.')
# References remain in the two-column body.
doc.add_paragraph('REFERENCES','Heading 1')
for i,key in enumerate(order,1):
 a,title,year,url,note=refs[key]
 authors=[]
 for author in a.split(' and '):
  if key in ['EU2024','EU2026','BPI2017']:authors.append(author);continue
  words=author.split();authors.append(' '.join(x[0]+'.' for x in words[:-1])+' '+words[-1])
 p=para(f'[{i}] '+', '.join(authors)+f', “{title},” {year}. '+('Preprint. ' if 'Preprint' in note else '')+url,small=True)
 p.paragraph_format.first_line_indent=Inches(-.13);p.paragraph_format.left_indent=Inches(.13)
# Wide charts are kept readable in a separate full-width figure appendix.
appendix=doc.add_section(WD_SECTION_START.NEW_PAGE);cols=appendix._sectPr.find(qn('w:cols'));cols.set(qn('w:num'),'1')
figs=[
 ('Fig1_cohort_timeline','Fig. 1. Cohort timeline at the first historical decision. The label-maturity gap separates current arrivals from the decision date.'),
 ('Fig2_decomposition','Fig. 2. Signed rolling decomposition with pointwise seven-day-block uncertainty. Missing intervals reflect unsupported overlap or resample support; this is not causal policy attribution.'),
 ('Fig3_group_effects','Fig. 3. Exploratory January–May versus June–November H60 contrasts with pointwise Newcombe intervals. Sparse OtherRare estimates are imprecise.'),
 ('Fig4_ratifier_states','Fig. 4. Simplified Ratifier pathways. Review-required dates are not actual human reviews; complete historical E execution count is zero.'),
 ('Fig5_heldout_simulation','Fig. 5. Held-out null behaviour and affected-group recall. All displayed alarm methods exceed the intended null-stream budget; low recall includes misses.'),
 ('Fig6_future_group_performance','Fig. 6. Scheduled future prediction by original operational group. All model families use the same future cases; OtherRare estimates are sparse.'),
 ('FigS1_rolling_power','Fig. S1. Exploratory rolling power at q=0.05. Forty independent seeds per cell are paired across settings. Larger q is not a comparison at equal false-alarm probability.')]
for i,(name,caption) in enumerate(figs):
 if i%2==0:
  if i:doc.add_page_break()
  h=doc.add_paragraph('APPENDIX A. RESEARCH FIGURES' if i<6 else 'APPENDIX B. POWER AND COVERAGE','Heading 1')
 p=doc.add_paragraph();p.paragraph_format.first_line_indent=0;p.paragraph_format.keep_with_next=True;p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 p.add_run().add_picture(str(root/'manuscript/figures'/f'{name}.png'),width=Inches(6.8))
 p=doc.add_paragraph(caption,'Caption');p.paragraph_format.first_line_indent=0;p.alignment=WD_ALIGN_PARAGRAPH.LEFT
 if i==6:
  para('At the selected benchmark q=0.005, exploratory W45 detection probability for a five-point Unspecified shift is 3/40, and for Leisure is 2/40. The larger q displayed above increases alarm opportunity and is not a successful recalibration. Coverage under minimum-count guards is a separate property: six of seven real-log groups are supported at all 32 saved decisions, leaving OtherRare unsupported. A non-alarm in that group is not evidence of acceptable treatment.')
  para('Interpretation of power is conditional on the generator, effects, onset-matching rule and fixed-horizon endpoint. This is not cross-bank validation, a causal policy simulation or a formal lower bound across all possible detectors.')
# Research title, not invented authorship, funding or publication metadata.
doc.core_properties.title='EquiDrift IEEE Style Research Manuscript';doc.core_properties.author='';doc.core_properties.comments=''
out=root/'deliverables/EquiDrift_IEEE_Detailed_Research_Manuscript.docx';doc.save(out)
plain='\n'.join(p.text for p in doc.paragraphs)
assert not re.search(r'Phase [1-7]|professor-requested|run_id|SHA256|require author completion|NULL_TABLE|MODEL_TABLE|CONTRAST_TABLE',plain)
assert len(doc.tables)==4
print(json.dumps({'output':str(out),'body_words':len(plain.split()),'references':len(order),'figures':7,'native_equations':len(doc.element.findall('.//'+qn('m:oMath')))},indent=2))
