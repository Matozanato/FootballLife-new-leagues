from pathlib import Path
import argparse
import hashlib
import json
import re

cli = argparse.ArgumentParser(description="Generate a private Sider loader for one world")
cli.add_argument("game",type=Path)
cli.add_argument("world")
cli.add_argument("output",type=Path)
cli.add_argument("--cups",type=Path,help="Optional JSON object mapping sample IDs to integers")
args = cli.parse_args()
if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",args.world):
    cli.error("Use one simple world directory name")
game = args.game.read_bytes()
if hashlib.sha256(game).hexdigest() != "b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b":
    cli.error("Unsupported FL_2027.exe")
mapping = {str(k): k for k in range(50000,50051)}
if args.cups:
    updates = json.loads(args.cups.read_text(encoding="utf-8-sig"))
    if not isinstance(updates,dict) or not updates.keys() <= mapping.keys():
        cli.error("Invalid cup alias")
    mapping.update(updates)
if any(type(v) is not int or not 1 <= v <= 65534 for v in mapping.values()) or len(set(mapping.values())) != len(mapping):
    cli.error("Cup identifiers must be unique integers in 1..65534")

def signature(match):
    start, length = map(int,match.groups())
    data = game[start:start+length]
    if len(data) != length or not 1 <= length <= 16:
        raise ValueError("Unexpected signature field")
    return "".join("\\%03d" % b for b in data)

source = Path(__file__).with_name("brasil_config.lua.in").read_text(encoding="utf8")
source = re.sub(r"\b500(?:[0-4][0-9]|50)\b",lambda m:str(mapping[m[0]]),source)
source = re.sub(r"@GAME_(\d+)_(\d+)@",signature,source)
source = source.replace("@WORLD@",args.world)
args.output.mkdir()
with (args.output/"brasil_config.lua").open("x",encoding="utf8",newline="\n") as f:
    f.write(source)
