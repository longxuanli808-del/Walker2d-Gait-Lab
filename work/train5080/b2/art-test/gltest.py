import ctypes as C, ctypes.util as U
G=C.CDLL(U.find_library('OpenGL'))
CGL=C.c_void_p
I=C.c_int
def F(name,ret,*args):
    fn=getattr(G,name);fn.argtypes=args;fn.restype=ret
    return fn
pick=F('CGLChoosePixelFormat',I,C.POINTER(I),C.POINTER(CGL),C.POINTER(I))
create=F('CGLCreateContext',I,CGL,CGL,C.POINTER(CGL))
use=F('CGLSetCurrentContext',I,CGL)
fmt=CGL()
count=I()
for attrs in ([70,0x00020400,99,0x3200,0],[70,0x00020400,0],[0]):
    ret=pick((I*len(attrs))(*attrs),C.byref(fmt),C.byref(count))
    if not ret:break
    print('No CGL match',attrs,ret)
if ret: print('No CGL format',ret);raise SystemExit(0)
ctx=CGL()
ret=create(fmt,None,C.byref(ctx))
if ret:print('No CGL context',ret);raise SystemExit(0)
assert use(ctx)==0
print(F('glGetString',C.c_char_p,I)(0x1F02))
from pathlib import Path
import re
def prepare(path,vertex):
    shader=Path(path).read_text()
    shader=re.sub(r'NUM_[A-Z0-9_]+|UNION_CLIPPING_PLANES|UNROLLED_LOOP_INDEX',lambda m: {'NUM_DIR_LIGHTS':'2','NUM_HEMI_LIGHTS':'1'}.get(m[0],'0'),shader)
    shader=re.sub(r'^\s*#pragma.*$', '', shader,flags=re.M)
    prefix="""#version 410 core
#define texture2D texture
#define HIGH_PRECISION
#define highp
#define lowp
#define mediump
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;
uniform bool isOrthographic;
"""
    if vertex:
        prefix+="""
#define attribute in
#define varying out
uniform mat4 modelMatrix;
uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
uniform mat3 normalMatrix;
attribute vec3 position;
attribute vec3 normal;
attribute vec2 uv;
"""
    else:
        prefix+="""
#define varying in
out vec4 pc_fragColor;
#define gl_FragColor pc_fragColor
vec4 linearToOutputTexel(vec4 v) { return v; }
"""
    return (prefix+shader).encode()
program=F('glCreateProgram',I)()
for f,kind in [('vertexShader.glsl',0x8B31),('fragmentShader.glsl',0x8B30)]:
    s=prepare(f,kind==0x8B31)
    obj=F('glCreateShader',I,I)(kind)
    F('glShaderSource',None,I,I,C.POINTER(C.c_char_p),C.POINTER(I))(obj,1,C.byref(C.c_char_p(s)),None)
    F('glCompileShader',None,I)(obj)
    result=I(); F('glGetShaderiv',None,I,I,C.POINTER(I))(obj,0x8B81,C.byref(result))
    log=C.create_string_buffer(10000)
    F('glGetShaderInfoLog',None,I,I,C.POINTER(I),C.c_char_p)(obj,10000,None,log)
    print(f,log.value)
    if not result.value:raise SystemExit(2)
    F('glAttachShader',None,I,I)(program,obj)
F('glLinkProgram',None,I)(program)
F('glGetProgramiv',None,I,I,C.POINTER(I))(program,0x8B82,C.byref(result))
F('glGetProgramInfoLog',None,I,I,C.POINTER(I),C.c_char_p)(program,10000,None,log)
print('Shader link',result.value,log.value)
assert result.value
