"""Compile the four independent HLSL variants with the installed shaderc C API.
Usage: python inspect_shader.py [libshaderc.so.1 or absolute path to a library]
The emitted text is SPIR-V assembly, not a GPU instruction trace.
"""
import ctypes as ct
import ctypes.util
import re
from pathlib import Path
import sys
dst=Path(__file__).resolve().parent
lib=sys.argv[1] if len(sys.argv)>1 else ct.util.find_library('shaderc') or ct.util.find_library('shaderc_shared') or 'libshaderc.so.1'
api=ct.CDLL(lib)
P=ct.c_void_p
S=ct.c_char_p
N=ct.c_size_t
I=ct.c_int
def bind(name,out,*args):
    f=getattr(api,'shaderc_'+name)
    f.argtypes=list(args)
    f.restype=out
    return f
compiler=bind('compiler_initialize',P)()
options=bind('compile_options_initialize',P)()
if not (compiler and options):
    raise RuntimeError('shaderc initialization failed')
bind('compile_options_set_source_language',None,P,I)(options,1) # HLSL
bind('compile_options_set_optimization_level',None,P,I)(options,2) # performance
compile_frag=bind('compile_into_spv_assembly',P,P,S,N,I,S,S,P)
release=bind('result_release',None,P)
status=bind('result_get_compilation_status',I,P)
error=bind('result_get_error_message',S,P)
length=bind('result_get_length',N,P)
address=bind('result_get_bytes',P,P)
source=dst.joinpath('Badge.hlsl').read_bytes()
try:
    for key,name in enumerate(('static_off','runtime','literal_zero','always_on')):
        src=('#define MODE %d\n'%key).encode()+source
        res=compile_frag(compiler,src,len(src),1,b'Badge.hlsl',b'main',options)
        if not res: raise RuntimeError('compiler returned null')
        try:
            if status(res):
                raise RuntimeError(error(res).decode())
            text=ct.string_at(address(res),length(res)).decode()
            dst.joinpath(name+'.spvasm').write_text(text,encoding='utf-8')
            instructions=re.findall(r'\bOpImageSample\w*\b',text)
            print(name,len(instructions),*instructions)
        finally:
            release(res)
finally:
    bind('compile_options_release',None,P)(options)
    bind('compiler_release',None,P)(compiler)
