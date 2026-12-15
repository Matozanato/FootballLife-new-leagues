"""Exercise the resolver without installing any runtime hooks."""
import ctypes as c
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

dll=c.CDLL(str(Path(sys.argv[1]).resolve()))
root=dll.fl26_bodykit_test_root
root.argtypes=[c.c_char_p,c.c_void_p]
resolve=dll.fl26_bodykit_resolve
resolve.argtypes=[c.c_char_p,c.c_char_p,c.c_uint64,c.c_char_p,c.c_int]
buf=c.create_string_buffer(512)
with TemporaryDirectory() as tmp:
    pid=b"99001"
    folder=Path(tmp)/pid.decode()/"#Win"
    folder.mkdir(parents=True)
    assert root(tmp.encode(),None)==1
    code=0xf51d942457c3
    assert resolve(pid,b"",code,buf,512)==0
    (folder/"pants_in_sub.fmdl").touch()
    assert resolve(pid,b"",code,buf,512)==2
    assert buf.value.endswith(b"/99001/pants_in_sub.fmdl")
    assert resolve(b"99002",b"",code,buf,512)==0
    assert resolve(pid,b"wrong/path",code,buf,512)==0
    assert resolve(pid,b"",code,buf,4)==0
print("Synthetic path resolution passed")
