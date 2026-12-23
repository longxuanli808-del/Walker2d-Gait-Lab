"""Exercise the renderer and Windows unpacker in an isolated temporary directory.

Nothing from this test is published. The second track reuses historical R0 clips
as test fixtures. A frame edit checks that both tracks update independently.
"""
from pathlib import Path
import json, hashlib, base64, tempfile, sys, subprocess, shutil
import build

sys.path.insert(0,str(build.STUDY))
from windows15 import compact, RECONSTRUCT, INSTALL


def write(path, value):
    path.write_text(json.dumps(value), encoding='utf8')


def fixture(root):
    old = build.ARCHIVES[0]
    results = root/'results'
    art = results/'p4e11/viewer/art.js'
    art.parent.mkdir(parents=True)
    shutil.copyfile(build.ART,art)
    folders=[results/'p4e14',results/'p4e15']
    src=old/build.ARM_ID
    for i,dest in enumerate(folders):
        dst=dest/build.ARM_ID
        dst.mkdir(parents=True)
        (dest/'diagnostics').mkdir()
        ck=build.read(src/'checkpoints.json')
        cfg=build.read(src/'config.json')
        if i:
            cfg.update(run='p4e15', source='p4e14/'+build.ARM_ID, lr=.0001, checkpoint=ck[2])
            ck=ck[2:]
        write(dst/'config.json',cfg)
        write(dst/'checkpoints.json',ck)
        for level in build.LEVELS:
            name=f'clip-{level}000000.json'
            clip=build.read(src/name)
            if i and level!=6:
                clip['frames'][11]['speed'] += .04
            write(dst/name,clip)
        q=build.read(old/'queue.json')
        scores={}
        for n, suffix in ((6,''),(8,''),(10,''),(10,'-hold')):
            prev=f's37401-flight0-{n}M{suffix}'
            tag=prev.replace('M','000000') if i else prev
            scores[tag]=q['scores'][prev]
            for ext in ('.scores.json','.json','.npz'):
                source=old/'diagnostics'/(prev+ext)
                out=dest/'diagnostics'/(tag+ext)
                if ext=='.npz':
                    shutil.copyfile(source,out)
                else:
                    data=build.read(source)
                    data['label']=tag
                    write(out,data)
        write(dest/'queue.json',dict(status='done',scores=scores))
    return tuple(folders)


def verify(root):
    folders=fixture(root)
    page=root/'Replay.html'
    build.build(folders,page)
    subprocess.run(['node',str(build.HERE/'test.js'),str(page)],check=True)
    records,_=build.load_clips(folders)
    blob,digest=compact(page.read_bytes(),build.ART.read_text(encoding='utf-8'),records)
    compile(RECONSTRUCT+INSTALL,'windows15','exec')
    inputs=dict(safe=lambda x:x, p=root, d=folders[1], json=json, hashlib=hashlib,
                blob=blob, digest=digest, base64=base64, Path=Path)
    exec(RECONSTRUCT,inputs)
    assert inputs['raw']==page.read_bytes()
    cfg=folders[1]/build.ARM_ID/'config.json'
    data=build.read(cfg)
    data['files']['gait_reward.py']='tampered'
    write(cfg,data)
    try:
        build.load_clips(folders)
    except ValueError as exc:
        assert 'rewards differ' in str(exc)
    else:
        raise AssertionError('Missed a reward mismatch')
    print('Verified lossless Windows reconstruction and mismatch rejection in isolation.')


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=build.HERE) as temp:
        verify(Path(temp))
