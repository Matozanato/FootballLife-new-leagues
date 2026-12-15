from pathlib import Path
import re,subprocess,sys,hashlib,json
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"host"))
from slots import fingerprint, load_mapping, translate
mapping = {}
if len(sys.argv) == 7 and sys.argv[5] == "--team-map":
    mapping = load_mapping(Path(sys.argv[6]))
elif len(sys.argv)!=5:
    sys.exit("build.py FL_2027.exe fl26swiss.dll zig.exe NEW_PRIVATE_DIR")
game,swiss,zig,out=[Path(p).resolve() for p in sys.argv[1:5]]
def verified(path,digest):
    b=path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=digest:
        sys.exit("Unsupported file "+path.name)
    return b
assets={'GAME':verified(game,'b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b'),
        'SWISS':verified(swiss,'0171d2df40a3f4193653f0857b11317533d6e69226aecec45950385db5a133c1')}
def substitute(m):
    source,start,length=m.groups()
    start,length=int(start),int(length)
    data=assets[source][start:start+length]
    if len(data)!=length or not 1<=length<=52:
        raise ValueError("Bad signature field")
    return ','.join(map(str,data))
out.mkdir()
for f in (Path(__file__).parent/'src').iterdir():
    if f.suffix in {'.h','.c','.lua'}:
        code=re.sub(r'@(GAME|SWISS)_(\d+)_(\d+)@',substitute,f.read_text(encoding='utf8'))
        if mapping and f.suffix in {".c", ".h"}:
            code = translate(code, mapping)
        (out/f.name).write_text(code,encoding='utf8')
def run(*args):
    subprocess.run(args,check=True,cwd=out)
run(zig,'cc','-O2','-fno-sanitize=undefined','test_cal_exchange.c','-o','test_cal_exchange.exe')
run(out/'test_cal_exchange.exe')
run(zig,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','fl26join.c','-lkernel32','-o','fl26join.dll')
receipt = dict(sha256=hashlib.sha256((out/"fl26join.dll").read_bytes()).hexdigest(),
               team_map=fingerprint(mapping))
(out/"build.json").write_text(json.dumps(receipt, indent=2), encoding="utf8")
print("Calendar checks passed. Private build SHA256", receipt["sha256"])
