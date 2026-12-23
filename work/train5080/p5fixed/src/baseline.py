"""Re-evaluate frozen R0 and R1 on the same new initial states per case."""
import sys,os,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
for var in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[var]='1'
from compare19 import ARMS,compare
from sample import publish,TASK
import torch, gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv,VecNormalize
from evaluate5 import evaluate,rescore

def main():
    torch.set_num_threads(1)
    root=ROOT/'results/p5fixed/baseline'
    root.mkdir(exist_ok=True)
    data=json.loads((HERE/'origins.json').read_bytes())
    review={}
    for i,(track,arms) in enumerate(ARMS.items(),1):
        starts=[51_000_000+10_000*i+k for k in range(20)]
        scores=[]
        for key in arms:
            record=data[key]
            f=ROOT/record['path']
            for ext,label in [('.zip','model'),('.pkl','norm')]:
                assert hashlib.sha256(f.with_suffix(ext).read_bytes()).hexdigest()==record[label]
            dest=root/key
            if not (dest/'score.json').exists():
                net=PPO.load(str(f.with_suffix('.zip')),device='cpu')
                norm=VecNormalize.load(str(f.with_suffix('.pkl')),DummyVecEnv([lambda:gym.make(TASK)]))
                try:
                    norm.training=norm.norm_reward=False
                    evaluate(net,norm,track,starts,dest,commands=False)
                finally:norm.close()
            result=rescore(dest)
            assert json.loads((dest/'score.json').read_bytes())==json.loads(json.dumps(result))
            assert result['starts']==starts and not result['commands'] and result['track']==track
            scores.append(result)
            print(track,key,result['walking'],result['symptom_n'],result['unloaded'],flush=True)
        review[track]=compare(track,*scores)
        print(track,review[track]['status'],review[track]['target_text'],flush=True)
    publish(root/'summary.json',review)
if __name__=='__main__':main()
