"""Export six textured boxes and the supplied in-place walk to glTF 2.0 (.glb).
Run with Python 3. No packages required. Inputs sit beside this script.
"""
import json, math, struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Each entry holds unit axes pointing right and up as seen from outside.
# The cross product of right and up is the outward normal.
FACES = {
    "front":  (( 1,0,0),(0,1, 0)),
    "back":   ((-1,0,0),(0,1, 0)),
    "right":  (( 0,0,-1),(0,1,0)),
    "left":   (( 0,0, 1),(0,1,0)),
    "top":    (( 1,0,0),(0,0,-1)),
    "bottom": (( 1,0,0),(0,0, 1)),
}
WIDTH = {"SCALAR":1, "VEC2":2, "VEC3":3, "VEC4":4}


def cross(a, b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))


def pad(b, fill=b'\0'):
    return b+fill*(-len(b)%4)


def chunk(tag, raw):
    return struct.pack('<I4s', len(raw), tag)+raw


def build(rig, png):
    assert png[:8]==b'\x89PNG\r\n\x1a\n' and png[12:16]==b'IHDR'
    w,h=struct.unpack_from('>II',png,16)
    assert (w,h)==(1024,1024)
    parts=rig['parts']
    assert len(parts)==6 and len({part['name'] for part in parts})==6
    motion=rig['motion']
    frames=motion['frames']
    fps=motion['fps']
    assert len(frames)>=2 and fps>0 and all(len(f['angles'])==6 for f in frames)
    assert abs(frames[0]['lift']-frames[-1]['lift'])<1e-6
    assert all(abs(a-b)<1e-6 for a,b in zip(frames[0]['angles'],frames[-1]['angles']))
    anim={'name':'B2 • In-place walk','channels':[],'samplers':[],
          'extras':{'loop':True,'fps':fps,'description':'Illustrative looping motion, not a recorded trajectory.'}}
    g={'asset':{'version':'2.0','generator':'B2 Six'},
       'scene':0, 'scenes':[{'name':'B2','nodes':[0]}],
       'nodes':[{'name':'B2','translation':[0,0,0],'children':list(range(1,7))}],
       'meshes':[], 'materials':[{'name':'B2 atlas','pbrMetallicRoughness':{
           'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':0.83}}],
       'samplers':[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}],
       'textures':[{'sampler':0,'source':0}], 'images':[],
       'animations':[anim], 'buffers':[{}], 'bufferViews':[], 'accessors':[]}
    data=bytearray()

    def view(raw, target=None):
        v={'buffer':0,'byteOffset':len(data),'byteLength':len(raw)}
        if target is not None:v['target']=target
        g['bufferViews'].append(v)
        data.extend(pad(raw))
        return len(g['bufferViews'])-1

    def acc(rows, kind, target=None, bounds=False):
        w=WIDTH[kind]
        assert rows and all(len(r)==w and all(math.isfinite(x) for x in r) for r in rows)
        is_index=target==34963
        fmt='<'+('H' if is_index else 'f')*w
        raw=b''.join(struct.pack(fmt,*r) for r in rows)
        item={'bufferView':view(raw,target),'type':kind,'componentType':5123 if is_index else 5126,'count':len(rows)}
        if bounds:
            cols=list(zip(*struct.iter_unpack(fmt,raw)))
            item.update(min=list(map(min,cols)),max=list(map(max,cols)))
        g['accessors'].append(item)
        return len(g['accessors'])-1

    for index,p in enumerate(parts):
        pivot,center,size=(p[k] for k in ('pivot','center','size'))
        assert all(len(a)==3 and all(math.isfinite(t) for t in a) for a in (pivot,center,size)) and min(size)>0
        xyz,normals,uv,tri=[],[],[],[]
        for face,(right,up) in FACES.items():
            normal=cross(right,up)
            left,top,r,b=p['uv'][face]
            assert 0<=left<r<=w and 0<=top<b<=h
            base=len(xyz)
            for x,y in ((-1,1),(-1,-1),(1,-1),(1,1)):
                xyz.append(tuple(center[j]-pivot[j]+size[j]*.5*(normal[j]+x*right[j]+y*up[j]) for j in range(3)))
                normals.append(normal)
                uv.append(((left if x<0 else r)/w,(top if y>0 else b)/h))
            tri.extend((base+i,) for i in (0,1,2,0,2,3))
        attrs={'POSITION':acc(xyz,'VEC3',34962,True), 'NORMAL':acc(normals,'VEC3',34962),
               'TEXCOORD_0':acc(uv,'VEC2',34962)}
        g['meshes'].append({'name':p['name'],'primitives':[{'attributes':attrs,'material':0,
                            'indices':acc(tri,'SCALAR',34963),'mode':4}]})
        g['nodes'].append({'name':p['name'],'translation':pivot,'rotation':[0,0,0,1],'mesh':index})

    clock=acc([(i/fps,) for i in range(len(frames))],'SCALAR',bounds=True)
    def track(i,path,values,kind):
        anim['channels'].append({'sampler':len(anim['samplers']),'target':{'node':i,'path':path}})
        anim['samplers'].append({'input':clock,'output':acc(values,kind),'interpolation':'LINEAR'})
    track(0,'translation',[(0,f['lift'],0) for f in frames],'VEC3')
    for i in range(6):
        quats=[]
        for frame in frames:
            a=frame['angles'][i]/2
            q=(math.sin(a),0.,0.,math.cos(a))
            if quats and sum(x*y for x,y in zip(quats[-1],q))<0:q=tuple(-v for v in q)
            quats.append(q)
        track(i+1,'rotation',quats,'VEC4')
    g['images'].append({'name':'B2 atlas','bufferView':view(png),'mimeType':'image/png'})
    g['buffers'][0]['byteLength']=len(data)
    js=pad(json.dumps(g,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf8'),b' ')
    body=chunk(b'JSON',js)+chunk(b'BIN\0',data)
    return struct.pack('<4sII',b'glTF',2,len(body)+12)+body


def check(glb,rig,png):
    """Reparse GLB. Check byte bounds, atlas, physical bounds, face orientation and every sample."""
    assert struct.unpack_from('<4sII',glb)==(b'glTF',2,len(glb))
    n,kind=struct.unpack_from('<I4s',glb,12)
    assert kind==b'JSON' and n%4==0
    g=json.loads(glb[20:20+n])
    blob=glb[28+n:]
    assert struct.unpack_from('<I4s',glb,20+n)==(len(blob),b'BIN\0')
    assert len(blob)==g['buffers'][0]['byteLength'] and len(blob)%4==0
    def read(i):
        v=g['bufferViews'][i]
        o,size=v['byteOffset'],v['byteLength']
        assert v['buffer']==0 and o%4==0 and 0<=o<o+size<=len(blob)
        return blob[o:o+size]
    assert read(g['images'][0]['bufferView'])==png
    def unpack(i):
        a=g['accessors'][i]
        fmt='<'+{5123:'H',5126:'f'}[a['componentType']]*WIDTH[a['type']]
        rows=list(struct.iter_unpack(fmt,read(a['bufferView'])))
        assert len(rows)==a['count']
        if 'min' in a:
            assert a['min']==list(map(min,zip(*rows))) and a['max']==list(map(max,zip(*rows)))
        return rows
    def close(a,b):
        assert len(a)==len(b) and all(abs(x-y)<1e-6 for x,y in zip(a,b)),(a,b)
    assert len(g['meshes'])==6 and g['nodes'][0]['children']==list(range(1,7))
    for node,p in zip(g['nodes'][1:],rig['parts']):
        close(node['translation'],p['pivot'])
        prim=g['meshes'][node['mesh']]['primitives'][0]
        pos,nor,uv=[unpack(prim['attributes'][k]) for k in ('POSITION','NORMAL','TEXCOORD_0')]
        indices=[r[0] for r in unpack(prim['indices'])]
        assert len(pos)==len(nor)==len(uv)==24 and len(indices)==36
        for axis,col in enumerate(zip(*pos)):
            mid=p['center'][axis]-p['pivot'][axis]
            extent=p['size'][axis]/2
            close((min(col),max(col)),(mid-extent,mid+extent))
        for i,(face,(right,up)) in enumerate(FACES.items()):
            k=4*i
            l,t,r,b=p['uv'][face]
            for j,(u,v) in enumerate(((l,t),(l,b),(r,b),(r,t))):
                close(uv[k+j],(u/1024,v/1024))
                close(nor[k+j],cross(right,up))
            for j,axis in [(k+3,right),(k+1,tuple(-a for a in up))]:
                close([a-b for a,b in zip(pos[j],pos[k])],[a*d for a,d in zip(axis,p['size'])])
        for i in range(0,36,3):
            a,b,c=(pos[k] for k in indices[i:i+3])
            normal=cross([x-y for x,y in zip(b,a)],[x-y for x,y in zip(c,a)])
            assert sum(x*y for x,y in zip(normal,nor[indices[i]]))>0
    anim=g['animations'][0]
    assert len(anim['channels'])==7
    frames=rig['motion']['frames']
    for ch in anim['channels']:
        track=anim['samplers'][ch['sampler']]
        times=unpack(track['input'])
        data=unpack(track['output'])
        assert len(frames)==len(data)==len(times)
        j=ch['target']['node']
        for k,f in enumerate(frames):
            close(times[k],(k/rig['motion']['fps'],))
            if j==0:close(data[k],(0,f['lift'],0))
            else:
                angle=f['angles'][j-1]/2
                assert abs(abs(math.sin(angle)*data[k][0]+math.cos(angle)*data[k][3])-1)<1e-6
                close(data[k][1:3],(0,0))


if __name__=='__main__':
    rig=json.loads((HERE/'rig.json').read_text(encoding='utf8'))
    atlas=(HERE/'atlas.png').read_bytes()
    data=build(rig,atlas)
    check(data,rig,atlas)
    dest=HERE/'B2-Six.glb'
    dest.write_bytes(data)
    print(f'{dest.name} • six boxes • 72 triangles • {len(rig["motion"]["frames"])} walk keys • {len(data)} bytes • verified')
