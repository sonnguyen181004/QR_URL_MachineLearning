import json,hashlib,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'models/experiment_compphish_v2';out=ROOT/'models/app_compphish_v2';out.mkdir(parents=True,exist_ok=True)
selection=ROOT/'reports/experiment_compphish_v2/selection_before_test.json'
s=json.loads(selection.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for mode in ('A','B'):shutil.copyfile(source/('XGBoost_'+mode+'.json'),out/('model_'+mode+'.json'))
assets=ROOT/'src/features/compphish_assets'
manifest={'bundle_version':'2.0.0','source_dataset':'CompPhish v4','model_family':'XGBoost','columns_A':s['split']['columns_A'],'columns_B':s['split']['columns_B'],'threshold_A':s['selected']['XGBoost_A']['validation']['threshold'],'threshold_B':s['selected']['XGBoost_B']['validation']['threshold'],'train_only_thresholds':s['split']['train_only_thresholds'],'model_A_sha256':sha(out/'model_A.json'),'model_B_sha256':sha(out/'model_B.json'),'selection_sha256':sha(selection),'feature_assets_sha256':{p.name:sha(p) for p in assets.iterdir() if p.is_file()},'xgboost_version':s['versions']['xgboost'],'note':'Published CompPhish extractor adapted to local files and offline PSL; 47 URL plus 23 HTML features.'}
(out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print('Packaged',out)
