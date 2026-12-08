"""Vendor the published extractor, replacing data-only pickle with audited JSON."""
from pathlib import Path
from zipfile import ZipFile
import json,pickle,pickletools
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'data/raw/CompPhish/CompPhish/feature extractor.zip'
dest=ROOT/'src/features/compphish_assets';dest.mkdir(parents=True,exist_ok=True)
with ZipFile(source) as z:
    prefix='feature extractor/'
    for name in ['Additional_Common_Methods.py','free_hosting_services.txt','sample_brands_new.csv','shortUrls.txt']:
        (dest/name).write_bytes(z.read(prefix+name))
    b=z.read(prefix+'gib_model.pki')
    safe={'PROTO','FRAME','EMPTY_DICT','MEMOIZE','MARK','SHORT_BINUNICODE','EMPTY_LIST','BINFLOAT','APPENDS','SETITEMS','STOP'}
    assert {op.name for op,_,_ in pickletools.genops(b)}<=safe
    data=pickle.loads(b)
    assert set(data)=={'mat','thresh'} and len(data['mat'])==27 and all(len(row)==27 for row in data['mat'])
    (dest/'gib_model.json').write_text(json.dumps(data),encoding='utf-8')
    text=z.read(prefix+'feature_Generator_with_brands.py').decode('utf-8').replace('\r\n','\n').replace('\r','\n')
text=text.replace('import pickle','import json\nfrom pathlib import Path\nASSETS=Path(__file__).resolve().parent\nOFFLINE_PSL=tldextract.TLDExtract(suffix_list_urls=(),cache_dir=None,include_psl_private_domains=True)')
text=text.replace('file_path_su = r"shortUrls.txt"','file_path_su = str(ASSETS/"shortUrls.txt")')
text=text.replace('file_path_fhs = r"free_hosting_services.txt"','file_path_fhs = str(ASSETS/"free_hosting_services.txt")')
text=text.replace('brand_names_file = "sample_brands_new.csv"','brand_names_file = str(ASSETS/"sample_brands_new.csv")')
text=text.replace('model_data = pickle.load(open(\'gib_model.pki\', \'rb\'))','model_data = json.loads((ASSETS/"gib_model.json").read_text(encoding="utf-8"))')
text=text.replace('tldextract.extract(', 'OFFLINE_PSL(')
assert 'pickle.load' not in text and 'tldextract.extract(' not in text
text='\n'.join(line.rstrip(' \t') for line in text.split('\n')).rstrip('\n')+'\n'
(dest/'feature_Generator_with_brands.py').write_text('# CompPhish v4 extractor, Goenka et al., CC BY 4.0; local resource and offline PSL paths adapted.\n'+text,encoding='utf-8',newline='\n')
print('Prepared local CompPhish extractor assets')
