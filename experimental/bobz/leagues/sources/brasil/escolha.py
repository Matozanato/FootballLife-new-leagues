"""Aplica escolhas do campeão por edição usando as duas inscrições da candidata."""
from pathlib import Path
import shutil
import sys
DIR=Path(__file__).resolve().parent

def aplicar_join(src):
    src=Path(src)
    p=src/'brasil_carreira.h'
    s=p.read_text('utf8')
    def repl(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError('Fonte de decisões incompatível: '+a[:65])
        s=s.replace(a,b)
    a='static int br_make_field(unsigned year,'
    repl(a,'#include "escolha.h"\n'+a)
    a='  brd_state_t sources[BRD_STATES];'
    repl(a,'  const sp_decision_t* choice=NULL;\n'+a)
    a='    unsigned fallback_year = br_opening_year ? br_opening_year + 1 : 2027;'
    repl(a,'''    const sp_decision_t* candidate=sp_choice(i,year);
    if(candidate) {
      if(!sp_available(candidate,higher,num_higher) || !sp_available(candidate,down,num_down) ||
         !sp_available(candidate,last32,32))return 0;
      sources[i].selective=&candidate->serie_d;sources[i].selective_count=1;choice=candidate;continue;
    }
'''+a)
    a='  return brd_assemble(result, higher, num_higher, down, num_down, sources, last32,\n                      br_ranking, br_ranking_size, br_fed_regions[0] ? br_fed_regions : 0);'
    repl(a,'''  uint32_t temp[BRD_TEAMS];
  int count=brd_assemble(choice?temp:result,higher,num_higher,down,num_down,sources,last32,
                         br_ranking,br_ranking_size,br_fed_regions[0]?br_fed_regions:0);
  if(choice) {
    if(!sp_correct(choice,temp,count,0))return 0;
    memcpy(result,temp,sizeof temp);
  }
  return count;''')
    p.write_text(s,'utf8')
    p=src/'fl26join.c'
    s=p.read_text('utf8')
    a='  uint32_t taken[26];'
    repl(a,'  const sp_decision_t* choice=NULL;\n'+a)
    a='      if (cup_only) {\n        const br_order_t* senior ='
    repl(a,'''      const sp_decision_t* candidate=sp_choice(j,year);
      if(candidate){
        if(!sp_available(candidate,taken,26))return 0;
        input[cursor++]=1;input[cursor++]=candidate->copa;choice=candidate;
      } else if (cup_only) {
        const br_order_t* senior =''')
    a='  return edition(year, input, (int)(cursor+br_ranking_size), br_ranking, br_ranking_size);'
    repl(a,'''  int n=(int)(cursor+br_ranking_size);
  if(choice) {
    typedef int (*qualify_fn)(const uint32_t*,int,uint32_t*,int);
    qualify_fn qualify=(qualify_fn)(void*)GetProcAddress(layer,"fl26_swiss_brcup_qualify");
    uint32_t field[128];
    if(!qualify || !sp_correct(choice,field,qualify(input,n,field,128),1))return 0;
  }
  return edition(year,input,n,br_ranking,br_ranking_size);''')
    p.write_text(s,'utf8')
    shutil.copyfile(DIR/'escolha.h',src/'escolha.h')

def loader(raw):
    s=raw.decode('utf8')
    if 'fl26_join_sp_escolha = true' in s:return raw
    nl='\r\n' if b'\r\n' in raw else '\n'
    a='local join_exports = {'
    key='            if symbol == "fl26_swiss_brregional" then key ='
    if s.count(a)!=1 or s.count(key)!=1:raise ValueError('Leitor do join incompatível')
    return s.replace(a,a+nl+'    fl26_join_sp_escolha = true,').replace(key,
        '            if symbol == "fl26_join_sp_escolha" then key = symbol .. ":" .. data[1] end'+nl+key).encode('utf8')

def receita(raw,save,captura,opcao):
    sys.path.insert(0,str(DIR.parent/'escolha_paulista'))
    from decidir import recibo
    d=recibo(captura,opcao,save.name,save.read_bytes())
    ordem=captura['classificacao']
    if len(ordem)>32:raise ValueError('Classificação da Paulista excede os 32 admitidos')
    ano=captura['ano_copa']+1
    dest=d['vagas']
    p=f'jline fl26_join_sp_escolha {ano} '
    marca=f'# FPF {ano} checkpoint '
    ls=[s for s in raw.decode('utf8').splitlines() if not s.startswith((p,marca))]
    ls.extend([marca+save.name+' '+captura['save_sha256'],p+' '.join(map(str,[dest['serie_d'],dest['copa_do_brasil'],*ordem]))])
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode('utf8'),d
