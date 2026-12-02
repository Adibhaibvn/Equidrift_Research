from pathlib import Path
import json,re,hashlib
import pandas as pd
r=Path('manuscript');p=r/'manuscript.md';s=p.read_text()
fig=pd.read_csv(r/'figure_captions.csv');images='\n## Figures\n\n'
for x in fig.itertuples():
 images+=f'![{x.figure}](figures/{x.figure}.png)\n\n{x.caption}\n\n'
s=s.replace('## References\n',images+'## References\n') if '## Figures' not in s else s;p.write_text(s)
m=pd.read_csv(r/'literature_matrix.csv');m['monitored_target']=m.relevance
m['case_mix_adjustment']='Not coded from limited inspection; no absence claim'
m['group_semantics']='Sensitive groups' ; m.loc[~m.key.isin(['Salazar2025','Peeperkorn2025','John2025']),'group_semantics']='Not a protected-group benchmark in this study'
m['sequential_assumptions']='See original method; not transferred to EquiDrift'
m['adaptation_and_human_semantics']='Not experimentally reproduced; capability conclusions limited to relevance statement'
m['evaluation_context']='Original publication context differs from the present experiment'
m.to_csv(r/'literature_matrix.csv',index=False)
loc={'3.1':'1–2','3.2':'3; 6.2; 7','3.3':'4; supplement S1–S2','3.4':'3; 7','3.5':'6.3; supplement S2–S5','3.6':'5; 6.1; 6.3; 8','3.7':'4–5; 6.4','3.8':'6.4; supplement S2','3.9':'4; supplement S1–S2','3.10':'7','3.11':'8'}
v=pd.read_csv(r/'review_response.csv');v['manuscript_location']=[loc.get(x.replace('PROF-',''),'See matching major concern and supplement; drafting specification incorporated') for x in v.review_id];v.to_csv(r/'review_response.csv',index=False)
prior={}
for i in range(1,6):
 a=json.loads(Path(f'docs/phase{i}_release_manifest.json').read_text());assert all(hashlib.sha256(Path(k).read_bytes()).hexdigest()==h for k,h in a['files'].items());prior[str(i)]=len(a['files'])
refs=set(m.key);used=set()
for c in re.findall(r'\[([A-Za-z][A-Za-z0-9; ]+)\]',s):used.update(x.strip() for x in c.split(';'))
assert used<=refs,(used-refs)
assert len(v)==38 and v.review_id.is_unique
assert len(s.split('## Abstract\n\n')[1].split('\n\nKeywords')[0].split())<200
assert '14.25%' in s and '15,322' in s and 'no updates' in s
for x in fig.itertuples():assert (r/'figures'/f'{x.figure}.png').is_file()
summary='''# Phase 6 writing completed for author review

Implemented the professor-review changes in an editable manuscript and supplement. Deliverables are in manuscript/: manuscript.md, supplement.md, references.bib, a 17-source literature matrix (14 research works plus the dataset and two laws), claim_evidence.csv, all 38 review responses, seven shared PNG/SVG exhibits with captions, journal_fit.md, cover_letter.md, scope_inquiry.md and declarations_for_authors.md.

The manuscript distinguishes established methods from implemented integration, causal policy identification from outcome decomposition, operational disparity from demographic fairness, and scheduled-model gains from absent EquiDrift adaptation gains. It reports failed held-out null calibration, missing rare-group support, outcome overlap and secondary rework findings. No thresholds, old experiments or frozen results were changed. The abstract is under 200 words. Numerical result tables are assembled from frozen CSVs.

Literature metadata and limited capability statements were checked against primary publisher/author records. Two related fairness/credit papers are labelled preprints; Salazar et al. is cited with its IEEE TNNLS early-access DOI. The matrix is a targeted context review, not an exhaustive full-text capability audit or a reproduced fairness-aware benchmark. Seventeen sources include 14 research works; the original 15–25-paper search target is not treated as a quota.

The closest issue is Generative-AI and Data-Driven Risk Intelligence: Operational, Credit and Responsible Lending in E-Commerce and Banking Platforms. Official indexed listings showed an open issue and 20 January 2027 deadline. Direct MDPI instructions/issue retrieval returned HTTP 429, so live deadline, scope acceptance, template and submission requirements remain final checks. No generative-AI, credit-default or welfare claim was added to force fit.

Verification checked all Phase 1–5 fingerprints unchanged, 38 response IDs, citation-key consistency, abstract length, shared figure presence and key outcome statements. This is an internal content check, not independent peer review. The manuscript has not yet been rendered as a journal-layout PDF. Author details and factual declarations remain incomplete; neither letter has been sent and no submission or public release has occurred.

Next is Phase 7: reproduce headline results in a clean location, independently check selected calculations where possible, convert/render the journal-layout manuscript and inspect every page, reconcile all numerical occurrences and citations, verify current journal requirements, package reproducibility materials and obtain author factual approval. Stronger claims about calibrated adaptive superiority, institutional policy changes, fairness-aware head-to-head performance or human-review effectiveness require additional research, not wording changes. The author-review draft is complete; submission readiness is not yet established.
'''
Path('docs/phase6_summary.md').write_text(summary)
audit={'phase':6,'prior_fingerprints_verified':prior,'references':len(m),'review_items':len(v),'manuscript_words':len(s.split()),'rendered_pdf':False,'author_facts_confirmed':False,'submitted':False}
Path('outputs/phase6').mkdir(exist_ok=True);Path('outputs/phase6/content_audit.json').write_text(json.dumps(audit,indent=2))
files=[*r.rglob('*'),Path('scripts/build_phase6.py'),Path('scripts/finalize_phase6.py'),Path('scripts/run_phase6.sh'),Path('docs/phase6_summary.md'),Path('outputs/phase6/content_audit.json')]
Path('docs/phase6_release_manifest.json').write_text(json.dumps({'phase':6,'files':{str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in files if x.is_file()}},indent=2))
print(json.dumps(audit,indent=2))
