from pathlib import Path
import hashlib, json, secrets
here=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
data={}
for track,prev in [('Rapid','p67confirm'),('Toe','p67extend')]:
    raw=(here.parent/prev/'private'/(track+'.packet.json')).read_bytes()
    archive=json.loads(raw)
    common="""This edit activates the following fixed command adapter with strength speed_weight. Progress uses the active tracking target in place of 1.30. For soft gait bonuses, step length references scale by sqrt(tracking_target/1.30), and interval references scale inversely. The 0.11 m step consistency width doubles for 50 actions when the target switches between slow, neutral and fast. Hard gait checks stay fixed. No change applies when both weights are zero. """
    if track=='Rapid':
        extra="""Run for 10 million transitions and then another 2 million transitions from that run's endpoint with the simulator reset and optimizer retained. From 4 million transitions, after 25 actions in a slow or fast block, use the mean forward speed over the last 25 actions. During slow blocks subtract speed_weight times 3 times positive overshoot above 1.10. During fast blocks subtract speed_weight times 2 times positive undershoot below 1.50. For the last 2 million transitions also subtract speed_weight times min(0.50, 1.35 times positive slow overshoot) times the current extra landing bonus during these slow windows. At evaluation only, normalized command deviations have gain 1.25."""
    else:
        extra="""Run for 10 million transitions. Stance duration credit uses the same interval scaling. From 2 million transitions, skip the first 250 actions of each episode and then subtract 0.5 times speed_weight times the shortfall of the tracking reward below 2.02. Double that penalty if the command is fast and filtered speed falls below the active target. At evaluation only, normalized command deviations have gain 2."""
    for k in 'CHF':
        rec=archive['arms'][k]
        q=rec['prompt']
        assert sha(q.encode())==rec['prompt_sha256']
        old="This changes only the reference used in the existing speed error. All other uses of TARGET stay fixed at 1.30. There is no additional speed penalty. Any existing support cost remains at its full setting."
        assert q.count(old)==1
        q=q.replace(old,common+extra)
        uid=secrets.token_hex(8)
        (here/'requests'/(uid+'.txt')).write_text(q)
        data[uid]=dict(arm=k,track=track,prompt=q,prompt_sha256=sha(q.encode()),source_packet=sha(raw),attempt=1)
with (here/'inputs.json').open('x') as f:json.dump(data,f,indent=2)
for t in ['Rapid','Toe']:print(sorted(k for k,v in data.items() if v['track']==t))
