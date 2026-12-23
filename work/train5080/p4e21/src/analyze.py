"""Separate the persistent toe support decision from secondary measurements."""
from compare19 import compare,score_panel
DEV=range(1840000,1840020)
def endpoint(stage,seed,score,controls):
    assert stage=='T1' and score['seed']==seed and score['steps']==8000000
    control=score_panel('Toe',controls[str(seed)],DEV,True)
    repair=score_panel('Toe',score,DEV,True)
    assert control['eligible'] and control['walking']==control['symptom_n']==20
    decision=compare('Toe',control,repair)
    decision['result']=f"{repair['walking']}/20 walks | toe {decision['target_text']} | {decision['status']}"
    return decision
