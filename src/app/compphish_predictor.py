"""XGBoost CompPhish A/B using the published 47/70-feature formulas."""
import sys,json,hashlib,math
from pathlib import Path
import numpy as np,xgboost as xgb
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'.webdeps'),str(ROOT/'src/features/compphish_assets'),str(ROOT/'.deps')]
import feature_Generator_with_brands as extractor
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class CompPhishPredictor:
    def __init__(self):
        base=ROOT/'models/app_compphish_v2';self.manifest=json.loads((base/'manifest.json').read_text(encoding='utf-8'));m=self.manifest
        assert xgb.__version__==m['xgboost_version']
        for p,h in m['feature_assets_sha256'].items():
            assert sha(ROOT/'src/features/compphish_assets'/p)==h
        self.models={}
        for mode,cut in [('A',47),('B',70)]:
            path=base/('model_'+mode+'.json');assert sha(path)==m['model_'+mode+'_sha256']
            model=xgb.Booster(model_file=path);assert model.num_features()==cut;self.models[mode]=model
        assert len(m['columns_A'])==47 and len(m['columns_B'])==70 and m['columns_B'][:47]==m['columns_A']
    def predict(self,url,html,mode):
        if mode not in self.models:raise ValueError('mode must be A or B')
        m=self.manifest;means=m['train_only_thresholds']
        extracted=extractor.extract_features(0,url,0,html or '',means['mean_phishing_url_length'],means['mean_phishing_domain_length'])
        cols=m['columns_'+mode]
        aliases={'presence_of_url_shortner':'presence_of_url_shortener'}
        features={c:float(extracted[aliases.get(c,c)]) for c in cols}
        values=np.array([[features[c] for c in cols]],dtype=np.float32)
        if not np.isfinite(values).all():raise ValueError('Non-finite feature')
        dm=xgb.DMatrix(values);model=self.models[mode]
        score=float(model.predict(dm)[0]);margin=float(model.predict(dm,output_margin=True)[0]);contrib=model.predict(dm,pred_contribs=True,approx_contribs=False)[0]
        residual=abs(float(contrib.astype(np.float64).sum())-margin)
        if residual>1e-4 or abs(1/(1+math.exp(-margin))-score)>1e-6:raise RuntimeError('SHAP mismatch')
        items=[{'feature':c,'label_vi':c.replace('_',' '),'value':features[c],'shap_log_odds':float(weight),'direction':'increase' if weight>0 else 'decrease' if weight<0 else 'neutral'} for c,weight in zip(cols,contrib[:-1])]
        items.sort(key=lambda item:abs(item['shap_log_odds']),reverse=True)
        threshold=float(m['threshold_'+mode])
        return {'status':'ok','model':'XGBoost-'+mode,'model_version':m['bundle_version'],'input_mode':'url_only' if mode=='A' else 'url_html','url':url,'score':score,'threshold':threshold,'prediction':int(score>=threshold),'features':features,'explanation':{'method':'native_exact_TreeSHAP','scale':'raw_margin_log_odds','top_features':items[:5],'additivity_residual':residual,'note':'Điểm mô hình không phải xác suất rủi ro thực tế.'}}
