@echo off
setlocal
echo Running Project A tests
pushd Project_A_PreEnhancement_Upload
call run_tests.sh
popd

echo Running Project B tests
pushd Project_B_PostEnhancement_Upload
call run_tests.sh
popd

echo Aggregating results
python - <<PY
import json,os
pa='Project_A_PreEnhancement_Upload/results/results_pre.json'
pb='Project_B_PostEnhancement_Upload/results/results_post.json'
outdir='results'
os.makedirs(outdir,exist_ok=True)
def load(p):
  if os.path.exists(p):
    with open(p) as f: return json.load(f)
  return []
pre=load(pa)
post=load(pb)
report={'pre':pre,'post':post}
with open(os.path.join(outdir,'aggregated_results.json'),'w') as f:
  json.dump(report,f,indent=2)
with open('compare_report.md','w') as f:
  f.write('# Compare Report\n\n')
  f.write('This is an automated aggregation of pre/post results. See results/aggregated_results.json')
print('Done')
PY

echo Completed run_all
endlocal
