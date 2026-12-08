"""Four CompPhish experiments. Domain-separated validation selects all settings."""
import csv,json,sys,time,hashlib,itertools,platform
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter
import numpy as np,sklearn,joblib,xgboost
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_score,recall_score,f1_score,confusion_matrix,roc_auc_score,average_precision_score
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.deps'))
import tldextract
PSL=tldextract.TLDExtract(suffix_list_urls=(),cache_dir=None,include_psl_private_domains=True)
SOURCE=ROOT/'data/processed/compphish/all_features.csv'
OUT=ROOT/'reports/experiment_compphish_v2';OUT.mkdir(parents=True,exist_ok=True)
MODELS=ROOT/'models/experiment_compphish_v2';MODELS.mkdir(parents=True,exist_ok=True)
with SOURCE.open(encoding='utf-8',newline='') as f:
    reader=csv.DictReader(f);cols=reader.fieldnames[3:];rows=list(reader)
assert len(cols)==70 and len(rows)==15343
ids=np.array([int(r['serial_number']) for r in rows]);y=np.array([int(r['label']) for r in rows]);x=np.array([[float(r[c]) for c in cols] for r in rows],dtype=np.float32)
assert np.isfinite(x).all() and set(y)=={0,1}
def group(url):
    try:host=(urlsplit(url).hostname or '').lower()
    except ValueError:host=''
    suffix=PSL(host);return suffix.top_domain_under_public_suffix or host or url.lower()
groups=np.array([group(r['url']) for r in rows]);assert all(groups)
best=None
for seed in [42,43,44,45,46]:
    folds=list(StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=seed).split(x,y,groups))
    for testfold in range(5):
        for valfold in range(5):
            if valfold==testfold:continue
            test=folds[testfold][1];val=folds[valfold][1];train=np.setdiff1d(np.arange(len(y)),np.r_[test,val],assume_unique=True)
            if not all(set(y[z])=={0,1} for z in (train,val,test)):continue
            ratio=y.mean()
            loss=sum(abs(len(z)/len(y)-target)+abs(y[z].mean()-ratio) for z,target in [(train,.6),(val,.2),(test,.2)])
            if best is None or loss<best[0]:best=(loss,seed,testfold,valfold,train,val,test)
assert best is not None
_,seed,testfold,valfold,train,val,test=best
assert not (set(groups[train])&set(groups[val]) or set(groups[train])&set(groups[test]) or set(groups[val])&set(groups[test]))
positive_urls=[rows[j]['url'] for j in train if y[j]==1]
def original_domain(url):
    dom=urlsplit(url).netloc
    return dom[4:] if dom.startswith('www.') else dom
mean_phishing_length=sum(map(len,positive_urls))/len(positive_urls)
mean_domain_length=sum(len(original_domain(u)) for u in positive_urls)/len(positive_urls)
x[:,cols.index('url_more_than_mean')]=np.array([len(r['url'])>=mean_phishing_length for r in rows],dtype=np.float32)
x[:,cols.index('domain_more_than_mean')]=np.array([len(original_domain(r['url']))>=mean_domain_length for r in rows],dtype=np.float32)
split={'method':'StratifiedGroupKFold, registered domain, 5 folds; choose seed/folds by size and class ratio without model scores','seed':seed,'test_fold':testfold,'validation_fold':valfold,'counts':{n:{'total':len(z),'legitimate':int(sum(y[z]==0)),'phishing':int(sum(y[z]==1)),'domains':len(set(groups[z]))} for n,z in [('train',train),('validation',val),('test',test)]},'columns_A':cols[:47],'columns_B':cols}
split['train_only_thresholds']={'mean_phishing_url_length':mean_phishing_length,'mean_phishing_domain_length':mean_domain_length}
(OUT/'split.json').write_text(json.dumps(split,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'splits.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f);w.writerow(['serial_number','split','label','registered_domain'])
    for name,z in [('train',train),('validation',val),('test',test)]:
        for j in z:w.writerow([ids[j],name,y[j],groups[j]])
def metrics(actual,prob,t):
    pred=prob>=t;tn,fp,fn,tp=confusion_matrix(actual,pred,labels=[0,1]).ravel()
    return {'threshold':float(t),'precision':float(precision_score(actual,pred,zero_division=0)),'recall':float(recall_score(actual,pred,zero_division=0)),'f1':float(f1_score(actual,pred,zero_division=0)),'fpr':float(fp/(fp+tn)),'roc_auc':float(roc_auc_score(actual,prob)),'average_precision':float(average_precision_score(actual,prob)),'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp)}
def threshold(actual,prob):
    options=np.round(np.arange(.05,.951,.01),2)
    t=max(options,key=lambda t:(f1_score(actual,prob>=t),-abs(t-.5)))
    return metrics(actual,prob,t)
def make(family,config,actual):
    if family=='RF':return RandomForestClassifier(n_estimators=300,random_state=42,n_jobs=4,class_weight='balanced',**config)
    return xgboost.XGBClassifier(random_state=42,n_jobs=4,tree_method='hist',learning_rate=.05,subsample=.9,colsample_bytree=.9,scale_pos_weight=float(sum(actual==0)/sum(actual==1)),eval_metric='logloss',**config)
configs={'RF':[dict(max_depth=d,min_samples_leaf=l) for d,l in itertools.product([12,None],[1,3])], 'XGBoost':[dict(max_depth=d,n_estimators=n) for d,n in itertools.product([3,5],[200,400])]}
selected={};models={};candidates=[]
for family in configs:
    for variant,cut in [('A',47),('B',70)]:
        name=family+'_'+variant;best_model=None
        for cfg in configs[family]:
            model=make(family,cfg,y[train]);start=time.perf_counter();model.fit(x[train,:cut],y[train]);elapsed=time.perf_counter()-start
            prob=model.predict_proba(x[val,:cut])[:,1];score=threshold(y[val],prob)
            record={'name':name,'config':cfg,'fit_seconds':elapsed,'validation':score};candidates.append(record)
            rank=(score['f1'],score['average_precision'],-abs(score['threshold']-.5))
            if best_model is None or rank>best_model[0]:best_model=(rank,record,model)
            print(name,cfg,'val F1',round(score['f1'],4),flush=True)
        _,record,model=best_model;selected[name]=record;models[name]=model
        joblib.dump(model,MODELS/(name+'.joblib'))
        if family=='XGBoost':model.save_model(MODELS/(name+'.json'))
deployment=max(['RF_B','XGBoost_B'],key=lambda n:(selected[n]['validation']['f1'],selected[n]['validation']['average_precision']))
selection={'selected':selected,'deployment_candidate_B':deployment,'selection_uses':'validation only','split':split,'versions':{'python':platform.python_version(),'sklearn':sklearn.__version__,'xgboost':xgboost.__version__,'numpy':np.__version__},'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest()}
(OUT/'selection_before_test.json').write_text(json.dumps(selection,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'validation_candidates.json').write_text(json.dumps(candidates,ensure_ascii=False,indent=2),encoding='utf-8')
results={};predictions={}
for name,model in models.items():
    cut=47 if name.endswith('_A') else 70
    prob=model.predict_proba(x[test,:cut])[:,1];predictions[name]=prob
    results[name]=metrics(y[test],prob,selected[name]['validation']['threshold'])
report={'test':results,'counts':split['counts'],'feature_count':{'A':47,'B':70},'selection':deployment,'warning':'These metrics are from the CompPhish held-out test only; performance on newly collected websites has not been established.'}
(OUT/'test_metrics.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'test_predictions.csv').open('w',encoding='utf-8',newline='') as f:
    names=list(models);w=csv.writer(f);w.writerow(['serial_number','label',*[v for n in names for v in (n+'_score',n+'_prediction')]])
    for k,j in enumerate(test):w.writerow([ids[j],y[j],*[v for n in names for v in (float(predictions[n][k]),int(predictions[n][k]>=selected[n]['validation']['threshold']))]])
print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
