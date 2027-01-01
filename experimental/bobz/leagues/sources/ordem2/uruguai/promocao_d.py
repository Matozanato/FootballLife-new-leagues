"""Grades para campos com acesso unilateral entre a D e a C (AUF, edição-base 2026)."""
from pathlib import Path
from divisional_d import CAMPO,configuracao as config_d
from primera_c import configuracao as config_c
from ligacao_auf import receita as vincular_bc

D,C=5120,17408

def modelos():
    orig=config_c()[0]
    for acesso in range(5):
        gd=[list(CAMPO[:12-acesso])]
        gc=[g.copy() for g in orig]
        for k in range(acesso):
            group=min(range(3),key=lambda i:(len(gc[i]),i))
            gc[group].append(0x3fffe-k)
        for rid,grupos in ((D,gd),(C,gc)):
            yield rid,grupos

def rodadas(grupos):
    jogos=[]
    for grupo in grupos:
        roda=list(grupo)
        if len(roda)%2:roda.append(0)
        for r in range(1,len(roda)):
            for i in range(len(roda)//2):
                a,b=roda[i],roda[-1-i]
                if a and b:jogos.append((r,b,a) if (r+i)%2 else (r,a,b))
            roda.insert(1,roda.pop())
    return jogos

def receita(raw):
    linhas=vincular_bc(raw).decode('utf8').splitlines()
    idx,=[i for i,l in enumerate(linhas) if l.startswith('league 5120 ')]
    if 'above=17408 ' not in linhas[idx]:linhas[idx]=linhas[idx].replace('promote=0','above=17408 promote=1',1)
    grade='xline fl26_swiss_brgrid '
    def nums(v):return ' '.join(map(str,v))
    exist=set(linhas)
    dias=[]
    datas={D:config_d()[1],C:config_c()[2][0]}
    calendarios={(r,d[1]) for r,d in datas.items()}
    for rid,grupos in modelos():
        n=sum(map(len,grupos))
        if (rid,n) in ((D,12),(C,28)):continue
        jogos=rodadas(grupos)
        rounds=max(r for r,_,_ in jogos)
        v=[rid,n|0x100|(0x400 if n%2 else 0),rounds,len(jogos),*(k for j in jogos for k in j)]
        l=grade+nums(v)
        if l not in exist:linhas.append(l)
        if (rid,rounds) not in calendarios:
            d=datas[rid][2:]
            # A primeira e a última data continuam dentro da janela da fase,
            # inclusive nos campos com mais rodadas que a edição de referência.
            ds=[d[0]+(d[-1]-d[0])*i//(rounds-1) for i in range(rounds)]
            dias.extend((rid,rounds,*ds))
            calendarios.add((rid,rounds))
    i,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    if dias and not linhas[i].endswith(nums(dias)):linhas[i]+=' '+nums(dias)
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(linhas)+nl).encode('utf8')

def aplicar_brasil(fonte):
    src=Path(fonte)
    h=src/'brasil_regional.h'
    s=h.read_text('utf8')
    if '#include "medias_b.h"' not in s:raise ValueError('Monte B–C antes da D–C')
    def repl(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError(a)
        s=s.replace(a,b)
    declaration='static int auf_dc_config(brreg_t*);'
    a='static int brreg_tables(const brreg_t*, int, br_row_t[BRREG_GROUPS][BRREG_GROUP_SIZE], br_row_t*);'
    repl(a,a+'\n'+declaration)
    a='    if (brreg_tables(config,config->year,groups,overall) != 12 || overall[0].played != 11) return 0;'
    repl(a,'''    int clubs=brreg_tables(config,config->year,groups,overall);
    if(clubs<8 || clubs>12 || overall[0].played!=clubs-1)return 0;''')
    a='  unsigned n = 0;\n  for (int g = 0; g < config->ngroups; g++) n += config->group_sizes[g];'
    repl(a,'''  brreg_t copy;
  if(config->league==5120 || config->league==17408) {
    copy=*config;
    if(!auf_dc_config(&copy))return 0;
    config=&copy;
  }
'''+a)
    a='  br_forro_tick(year, day);'
    repl(a,'''  for(int i=0;i<brreg_count;i++)
    if(brreg[i].league==5120 || brreg[i].league==17408)auf_dc_config(&brreg[i]);
'''+a)
    a='    if (config.active == BRREG_STATE) {\n      int played = 0;'
    repl(a,'    if((config.league==5120 || config.league==17408) && !auf_dc_config(&config))return 0;\n'+a)
    a='#include "medias_b.h"'
    repl(a,'''#include "auf_campos.h"
__declspec(dllexport) int fl26_swiss_auf_d_acesso(uint32_t year,uint32_t* id)
{
  uint32_t winner=0;
  if(!id || year<2026 || year>2999 || !auf_d_promoted((uint16_t)year,&winner))return 0;
  *id=winner>>14;
  return *id!=0;
}
'''+a)
    h.write_text(s,'utf8')
    rows=['#define AUF_CAMPOS_VARIAVEIS 1','static int auf_dc_config(brreg_t* cfg)','{','  unsigned char* rec=get_rec(cfg->league);','  if(!rec)return 0;','  unsigned clubs=rec_count(rec);']
    for rid,grupos in modelos():
        n=sum(map(len,grupos))
        rows.append(f'  if(cfg->league=={rid} && clubs=={n}) {{')
        games=sum(len(g)*(len(g)-1)//2 for g in grupos)
        rows.append(f'    cfg->ngroups={len(grupos)};cfg->games={games};')
        for i,g in enumerate(grupos):
            lit=','.join(map(str,g))
            rows.extend((f'    static const uint32_t g{i}[]={{{lit}}};',f'    cfg->group_sizes[{i}]={len(g)};memcpy(cfg->ids[{i}],g{i},sizeof g{i});'))
        rows.append('    return 1;\n  }')
    rows.extend(('  return 0;','}'))
    (src/'auf_campos.h').write_text('\n'.join(rows)+'\n','utf8')
    # An odd group padded to an even width must retain its own grade, even
    # when a second registered edition also has the padded width.
    h=src/'brasil_grid.h'
    s=h.read_text('utf8')
    a='  const brgrid_t* plan = 0;'
    if s.count(a)!=1:raise ValueError(a)
    if '#define BRGRID_REGS 128' in s:s=s.replace('#define BRGRID_REGS 128','#define BRGRID_REGS 160',1)
    h.write_text(s.replace(a,'''  if((reg==5120 || reg==17408) && n && ((const uint32_t*)clubs->b)[n-1]>>14==0x3ffffu)n--;
'''+a),'utf8')

def aplicar_join(fonte):
    p=Path(fonte)/'fl26join.c'
    s=p.read_text('utf8')
    a='  regional_exchange(closed, nclosed, blk, mask, 0, 0);'
    if s.count(a)!=1 or 'fl26_swiss_auf_table' not in s:raise ValueError('Monte a ligação B–C no join')
    extra='''
  /* AUF 2026 admits the champion from D to C without sending a C side down. */
  int has_c=0,has_d=0;
  for(int j=0;j<nclosed;j++){has_c|=closed[j]==17408;has_d|=closed[j]==5120;}
  if(has_c && has_d && cal_exchanged(17408)) {
    uint32_t field_c[CAL_MAXCLUBS],field_d[CAL_MAXCLUBS],winner=0;
    int nc=cal_list(17408,field_c),nd=cal_list(5120,field_d);
    HMODULE layer=GetModuleHandleA("fl26brasil.dll");
    typedef int (*promotion_fn)(uint32_t,uint32_t*);
    promotion_fn promotion=layer?(promotion_fn)(void*)GetProcAddress(layer,"fl26_swiss_auf_d_acesso"):NULL;
    if(nc>=28 && nc<32 && nd>8 && nd<=12 && nc+nd==40 && promotion &&
       promotion(calendar_closing_year(game_date())-1,&winner)) {
      int k=club_find(field_d,nd,winner<<14);
      if(k>=0 && club_find(field_c,nc,winner<<14)<0) {
        unsigned char* cr=(unsigned char*)find_record(17408);
        unsigned char* dr=(unsigned char*)find_record(5120);
        if(!cr || !dr)return;
        uint32_t promoted=field_d[k];
        field_c[nc++]=promoted;
        memmove(field_d+k,field_d+k+1,(size_t)(nd-k-1)*sizeof *field_d);nd--;
        vec32_t vc={field_c,field_c+nc,field_c+CAL_MAXCLUBS},vd={field_d,field_d+nd,field_d+CAL_MAXCLUBS};
        *(uint32_t*)(dr+0x30c)=(*(uint32_t*)(dr+0x30c)&~0x7fu)|(unsigned)nd;
        *(uint32_t*)(cr+0x30c)=(*(uint32_t*)(cr+0x30c)&~0x7fu)|(unsigned)nc;
        ((setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA))(5120,&vd,1);
        ((setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA))(17408,&vc,1);
        logf("AUF: %u gained promotion from D to C, new fields %d/%d",winner,nc,nd);
      }
    }
  }
'''
    orig='g_cpair[i].up == id || g_cpair[i].low == id'
    if s.count(orig)!=1:raise ValueError('Filtro da troca do jogo incompatível')
    s=s.replace(orig,orig+' || (id==5120 && g_cpair[i].low==17408)')
    p.write_text(s.replace(a,extra+a),'utf8')
