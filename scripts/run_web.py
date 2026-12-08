from pathlib import Path
import sys,argparse
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.webdeps'));sys.path.insert(0,str(ROOT/'src'))
import uvicorn
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8768);args=parser.parse_args()
    uvicorn.run('app.web:app',host='127.0.0.1',port=args.port,access_log=False)
