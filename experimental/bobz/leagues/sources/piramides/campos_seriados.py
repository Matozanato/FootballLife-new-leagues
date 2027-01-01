"""Liga cortes de uma inscrição física do editor aos regulamentos da edição na carreira."""
from pathlib import Path
import shutil

DIR=Path(__file__).resolve().parent


def loader(raw):
    old=raw.decode('utf8')
    if 'function m.campos_seriados(' in old:
        return raw
    sep='\r\n' if '\r\n' in old else '\n'
    s=old.replace('\r\n','\n')
    def trocar(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError('Leitor de blocos incompatível em '+a[:55])
        s=s.replace(a,b)
    trocar('clubes_por_estado = {}}','clubes_por_estado = {}, fieldblocks = {}}')
    a='        if kind == "brpickuf" then'
    trocar(a,'''        if kind == "fieldblock" then
            local block = values(content)
            assert(#block == 6, "inscrição em blocos requer CID, ano, RID, início, tamanho e total")
            out.fieldblocks[#out.fieldblocks+1]=block
        elseif kind == "brpickuf" then''')
    a='local function load_config(module, calls)'
    trocar(a,(DIR/'campos_seriados.lua').read_text('utf8')+'\n'+a)
    a='    load_config(join, config.join)'
    trocar(a,r'''    if #config.fieldblocks>0 then
        local db=root.."\\livecpk\\_FL26Brasil\\common\\etc\\pesdb\\"
        m.campos_seriados(config,read_world(db.."CompetitionEntry.bin"),read_world(db.."CompetitionRegulation.bin"))
    end
'''+a)
    return s.replace('\n',sep).encode('utf8')


def aplicar_join(src):
    p=src/'fl26join.c'
    s=p.read_text('utf8')
    a='  calendar_cup_field(cid);'
    b='static int br_state_matches(uint16_t reg, const uint32_t* expected, unsigned size)'
    c='static void calendar_cup_field(uint16_t cid);'
    if any(s.count(x)!=1 for x in (a,b,c)):
        raise ValueError('Consumidor de inscrição da carreira incompatível')
    s=s.replace(c,c+'\nstatic void seed_field_blocks(uint16_t reg);')
    s=s.replace(a,'  seed_field_blocks(cid);\n'+a)
    s=s.replace(b,'#include "campos_seriados.h"\n'+b)
    a='static void br_state_reapply(uint16_t cid) { (void)cid; }'
    if s.count(a)!=1:raise ValueError('Consumidor de teste incompatível')
    p.write_text(s.replace(a,'static void seed_field_blocks(uint16_t reg) { (void)reg; }\n'+a),'utf8')
    shutil.copyfile(DIR/'campos_seriados.h',src/'campos_seriados.h')
