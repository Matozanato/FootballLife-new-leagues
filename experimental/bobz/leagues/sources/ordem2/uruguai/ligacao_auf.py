"""Conecta a apuração de duas vagas C–B com a renovação de inscrições da candidata."""
import json
from pathlib import Path
import shutil

DIR=Path(__file__).resolve().parent

def aplicar_brasil(fonte):
    src=Path(fonte)
    h=src/'brasil_regional.h'
    text=h.read_text('utf8')
    marker='/* -1: another format; 0: an incomplete edition; positive: complete, with real team handles. */'
    if text.count(marker)!=1 or 'fl26_swiss_auf_c_acessos' not in text:
        raise ValueError('Monte a Primera C antes da ligação')
    b=src/'fl26swiss.c'
    main=b.read_text('utf8')
    if 'static uint32_t state_check(const state_rec_t* r)' not in main:
        raise ValueError('Formato de histórico ausente')
    for name in ('medias_b.h','historico_b.h'):
        shutil.copyfile(DIR/name,src/name)
    hist=json.loads((DIR/'medias_b.json').read_text('utf8'))['edicoes']
    lines=[]
    for y,rows in hist.items():
        if len(rows)!=14 or len({r[0] for r in rows})!=14:raise ValueError('Edição histórica incompleta')
        lines.append('static const auf_season_row_t auf_b_'+y+'[14]={')
        lines.extend(f'    {{{r[0]},{r[4]},{r[5]}}},' for r in rows)
        lines.append('};')
    (src/'auf_b_abertura.h').write_text('\n'.join(lines)+'\n','utf8')
    h.write_text(text.replace(marker,'#include "medias_b.h"\n\n'+marker),'utf8')
    b.write_text(main+'\n#include "historico_b.h"\n','utf8')

def aplicar_join(fonte):
    p=Path(fonte)/'fl26join.c'
    s=p.read_text('utf8')
    marker='    if(ra<0)ra=cal_table(p->up,ta,pa);'
    if s.count(marker)!=1:raise ValueError('Monte o join do Equador antes da AUF')
    nova='''    if(p->up==345 && p->low==17408) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      ec_table_fn read=layer?(ec_table_fn)(void*)GetProcAddress(layer,"fl26_swiss_auf_table"):NULL;
      if(!read || p->n!=2)continue;
      int year=calendar_closing_year(game_date())-1;
      ra=read(p->up,year,ta,pa,CAL_MAXCLUBS);
      rb=read(p->low,year,tb,pb,CAL_MAXCLUBS);
      if(ra<=0 || rb<=0)continue;
      eligible=NULL;
    }
'''
    p.write_text(s.replace(marker,nova+marker),'utf8')

def receita(raw):
    text=raw.decode('utf8')
    linhas=text.splitlines(keepends=True)
    for rid,orig,nova in [(345,'demote=0','demote=2'),(17408,'promote=0','above=345 promote=2')]:
        idx,=[i for i,l in enumerate(linhas) if l.startswith(f'league {rid} ')]
        if nova not in linhas[idx]:
            if orig not in linhas[idx]:raise ValueError(f'Verifique os vínculos já configurados do {rid}')
            linhas[idx]=linhas[idx].replace(orig,nova,1)
    return ''.join(linhas).encode('utf8')
