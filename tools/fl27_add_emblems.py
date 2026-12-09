# -*- coding: utf-8 -*-
import sys, re, shutil, time

sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
from pathlib import Path

W = Path(
    r"D:\SP Football Life 2027 - copia (2)\SiderAddons\livecpk\_FL26Fusion\fl26world.txt"
)
M = Path(r"D:\SP Football Life 2027 - copia (2)\SiderAddons\modules\fl26world.txt")
EMB = Path(
    r"D:\SP Football Life 2027 - copia (2)\SiderAddons\livecpk\_FL26Fusion\common\render\symbol\emblemLc"
)
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups\pre-emblems-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
shutil.copy2(W, bak / "fl26world.txt")
if M.exists():
    shutil.copy2(M, bak / "modules-fl26world.txt")
have = {
    int(m.group(1))
    for n in (p.name for p in EMB.glob("emb_99*.png"))
    if (m := re.match(r"emb_(\d+)", n))
}
print("PNG 9900-9917 presentes:", [i for i in range(9900, 9918) if i in have])
text = W.read_text(encoding="utf-8-sig")
nl = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
emb = "emblems=0:9900,1:9901,2:9902,3:9903,4:9904,5:9905,6:9910,7:9906,8:9907,9:9908,10:9909,11:9916,12:9917"
for i, L in enumerate(lines):
    if L.startswith("confgroups "):
        lines[i] = (
            re.sub(r"\bemblems=\S+", emb, L) if "emblems=" in L else L + " " + emb
        )
        print("emblems en linea:", "emblems=" in lines[i])
W.write_text(nl.join(lines) + nl, encoding="utf-8")
if M.exists():
    M.write_text(nl.join(lines) + nl, encoding="utf-8")
print("backup:", bak)
