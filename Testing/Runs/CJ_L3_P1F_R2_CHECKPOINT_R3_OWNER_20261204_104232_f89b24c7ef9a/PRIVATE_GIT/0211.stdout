import pathlib, hashlib, json, zipfile, stat
W=pathlib.Path(__file__).absolute().parents[1];P=W.parent;D=W/'CJ_Docker_Collector_v1.1_L3_P1F_R2'
sha=lambda b:hashlib.sha256(b).hexdigest()
rs=list((W/'isolated_evidence').iterdir());assert len(rs)==1
R=rs[0];report=json.loads((R/'RESULTS.json').read_bytes());assert report['total_passed']==report['total_expected']==360 and report['status']=='PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED';assert (R/'RESULTS.sha256').read_text().strip()==sha((R/'RESULTS.json').read_bytes())
assert (W/'BUILD_EVIDENCE/BUILD.exit').read_text().strip()=='0' and (W/'RUN_EVIDENCE/RUN.exit').read_text().strip()=='0'
assert 'BUILD_CHECKS 23 PASS' in (W/'BUILD_EVIDENCE/BUILD.stdout').read_text()
files={D.name+'/'+p.name:p.read_bytes() for p in D.iterdir() if p.is_file()};assert len(files)==38 and len(list(D.iterdir()))==38
assert len(report['source_pins'])==38
for p in D.iterdir():
 b=p.read_bytes();assert (R/'SOURCE'/p.name).read_bytes()==b and report['source_pins'][p.name]=={'sha256':sha(b),'size':len(b)}
assert len(list((R/'SOURCE').iterdir()))==38
for label,counts in report['tests'].items():assert counts['passed']==counts['count'] and counts['log_sha256']==sha((R/(label+'_TESTS.txt')).read_bytes())
assert report['f_samples_sha256']==sha((R/'F_SAMPLES.json').read_bytes());samples=json.loads((R/'F_SAMPLES.json').read_bytes());assert samples[0]['status']=='PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED' and samples[1]['status']=='BLOCKED'
for sample in samples:
 assert sample['baseline_approved'] is False and sample['release']=='V1_NO_GO'
 for row in sample['evidence_chain']:
  hits=list(R.glob('CJ_E_'+sample['run_id']+'/CJ_E_'+row['endpoint_run']+'/'+row['operation']+'.json'));assert len(hits)==1 and sha(hits[0].read_bytes())==row['sha256']
 assert sha((R/('CJ_E_'+sample['run_id'])/'SUMMARY.json').read_bytes())==sample['summary_sha256']
# Include complete actual run, including saved SOURCE and representative evidence chains.
evidence=dict(files)
for directory in ['BUILD_SOURCE','BUILD_EVIDENCE','RUN_EVIDENCE','isolated_evidence']:
 for p in sorted((W/directory).rglob('*')):
  if p.is_file():
   assert not p.is_symlink() and stat.S_ISREG(p.stat().st_mode);n=p.relative_to(W).as_posix();assert n not in evidence;evidence[n]=p.read_bytes()
results={}
for name,members in [('CJ_L3_P1F_R2_WINDOWS.zip',files),('CJ_L3_P1F_R2_ISOLATED_EVIDENCE.zip',evidence)]:
 out=P/name
 with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for n,b in sorted(members.items()):z.writestr(n,b)
 with zipfile.ZipFile(out) as z:
  assert len(z.namelist())==len(members) and set(z.namelist())==set(members) and z.testzip() is None and all(z.read(n)==b for n,b in members.items())
 results[name]={'sha256':sha(out.read_bytes()),'size':out.stat().st_size,'entries':len(members)}
print(json.dumps({'run':R.name,'report_sha256':sha((R/'RESULTS.json').read_bytes()),'source_exact':38,'results':results},indent=2))
