"""No treatment keys or intervention configuration are needed here."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import blind
if __name__=='__main__':
    scores=blind.score(sys.argv[2:])
    with Path(sys.argv[1]).open('x',encoding='utf8') as f:json.dump(scores,f,allow_nan=False,sort_keys=True)
