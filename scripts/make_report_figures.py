"""Publication-oriented charts from the saved CompPhish v2 metrics."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/figures';OUT.mkdir(parents=True,exist_ok=True)
data=json.loads((ROOT/'reports/experiment_compphish_v2/test_metrics.json').read_text(encoding='utf-8'))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white','axes.labelcolor':'black','text.color':'black','axes.edgecolor':'black','xtick.color':'black','ytick.color':'black'})
black='black'

# Diagram uses boxes rather than an imported illustration, so every step is auditable.
fig,ax=plt.subplots(figsize=(9.5,2.9));ax.set_xlim(0,12);ax.set_ylim(0,3.2);ax.axis('off')
boxes=[(.2,1.8,3.35,.9,'Ảnh QR hoặc URL nhập'),(4.3,1.8,3.35,.9,'Giải mã, chuẩn hóa URL'),(8.4,1.8,3.35,.9,'47 cột URL; XGBoost-A'),(8.4,.3,3.35,.9,'Tải HTML an toàn'),(4.3,.3,3.35,.9,'70 cột; XGBoost-B'),(.2,.3,3.35,.9,'Kết quả A/B và SHAP')]
for i,(x,y,w,h,label) in enumerate(boxes):
    ax.add_patch(plt.Rectangle((x,y),w,h,facecolor='white',edgecolor='black',linewidth=1.5,joinstyle='round'))
    ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=12,fontweight='bold',color=black)
for xa,xb,y in [(3.55,4.3,2.25),(7.65,8.4,2.25),(8.4,7.65,.75),(4.3,3.55,.75)]:
    ax.annotate('',xy=(xb,y),xytext=(xa,y),arrowprops={'arrowstyle':'->','lw':1.7,'color':black})
ax.annotate('',xy=(10.075,1.2),xytext=(10.075,1.8),arrowprops={'arrowstyle':'->','lw':1.7,'color':black})
ax.text(.2,2.95,'QR chỉ cung cấp URL; mô hình học từ URL và HTML.',fontsize=11,color=black)
ax.text(.2,.03,'Nếu HTML không có, chỉ công bố A và nêu lý do B chưa chạy.',fontsize=10.5,color=black)
fig.tight_layout();fig.savefig(OUT/'pipeline.png',dpi=210,bbox_inches='tight');plt.close(fig)

counts=data['counts'];names=['Train','Validation','Test'];x=np.arange(3);leg=np.array([counts[k]['legitimate'] for k in ['train','validation','test']]);phish=np.array([counts[k]['phishing'] for k in ['train','validation','test']]);fig,ax=plt.subplots(figsize=(8.8,4));ax.bar(x,leg,label='Hợp lệ',color='white',edgecolor=black,hatch='///',width=.55);ax.bar(x,phish,bottom=leg,label='Phishing',color='#D0D0D0',edgecolor=black,hatch='...',width=.55)
for i in range(3):ax.text(i,(leg[i]+phish[i])+120,f"{leg[i]+phish[i]:,}".replace(',','.'),ha='center',fontweight='bold',color=black)
ax.set_xticks(x,names);ax.set_ylabel('Số mẫu');ax.legend(frameon=False,ncol=2,loc='upper right');ax.set_ylim(0,10600);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True);fig.tight_layout();fig.savefig(OUT/'dataset_split.png',dpi=210,bbox_inches='tight');plt.close(fig)

models=['RF_A','XGBoost_A','RF_B','XGBoost_B'];labels=['RF-A','XGB-A','RF-B','XGB-B'];shades=['white','#D9D9D9','#A8A8A8','#777777'];hatches=['///','...','xx',''];m=data['test'];fig,axs=plt.subplots(1,2,figsize=(10.4,4.1),gridspec_kw={'width_ratios':[1,1]})
for ax,key,title in [(axs[0],'f1','F1 lớp phishing'),(axs[1],'fpr','Tỷ lệ cảnh báo nhầm FPR')]:
    vals=[m[n][key]*100 for n in models];bars=ax.bar(labels,vals,color=shades,edgecolor=black,width=.63)
    for bar,hatch in zip(bars,hatches):bar.set_hatch(hatch)
    for b,v in zip(bars,vals):ax.text(b.get_x()+b.get_width()/2,b.get_height()+(.65 if key=='f1' else .12),f'{v:.2f}%',ha='center',fontsize=9,fontweight='bold')
    ax.set_title(title,fontweight='bold',loc='left');ax.set_ylabel('Phần trăm');ax.set_ylim(0,104 if key=='f1' else 9);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
fig.tight_layout(w_pad=2);fig.savefig(OUT/'f1_fpr.png',dpi=210,bbox_inches='tight');plt.close(fig)

fig,ax=plt.subplots(figsize=(9.2,4));x=np.arange(4);w=.35;fp=[m[n]['fp'] for n in models];fn=[m[n]['fn'] for n in models];a=ax.bar(x-w/2,fp,w,label='Cảnh báo nhầm FP',color='white',edgecolor=black,hatch='///');b=ax.bar(x+w/2,fn,w,label='Bỏ sót FN',color='#A8A8A8',edgecolor=black,hatch='...')
for bars in (a,b):
    for bar in bars:ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+2,str(int(bar.get_height())),ha='center',fontsize=9)
ax.set_xticks(x,labels);ax.set_ylabel('Số mẫu trên tập test');ax.set_ylim(0,150);ax.legend(frameon=False,ncol=2);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True);fig.tight_layout();fig.savefig(OUT/'errors.png',dpi=210,bbox_inches='tight');plt.close(fig)
print('Generated',len(list(OUT.glob('*.png'))),'figures in',OUT)
