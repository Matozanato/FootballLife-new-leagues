"""Compõe os grupos da LigaPro no registrador já usado pelos quadrangulares de estaduais."""
from pathlib import Path
import shutil


def aplicar_fontes(fonte):
    p=fonte/'brasil_regional.h'
    s=p.read_text('utf8')
    def trocar(antes,depois):
        nonlocal s
        if s.count(antes)!=1:raise ValueError('Fonte incompatível para fase LigaPro: '+antes[:100])
        s=s.replace(antes,depois)
    inicio='__declspec(dllexport) int fl26_swiss_brstate_pool(const uint32_t* v, int n)'
    trocar(inicio,'#include "equador.h"\n\n'+inicio)
    trocar('v[1] > 1022 || !brreg_grid((uint16_t)v[1], n - 5)',
           '(v[1] > 1022 && (!ec_fonte(v[1]) || ec_fonte(v[1]) != v[0])) || !brreg_grid((uint16_t)v[1], n - 5)')
    trocar('if (config->active != BRREG_DIRECT)\n      br_count(groups[g]',
           'int ec = config->active == BRREG_TABLE && ec_ativo(config->league, year);\n'
           '    if (ec && !ec_ordem(groups[g], count, config->league, 0, year)) return 0;\n'
           '    if (!ec && config->active != BRREG_DIRECT)\n      br_count(groups[g]')
    trocar('} else br_sort(groups[g], count);','} else if (!ec) br_sort(groups[g], count);')
    trocar('unsigned char* registration = get_rec(pool->reg);',
           'if (ec_fonte(pool->reg) && !ec_ativo(pool->source,year)) continue;\n'
           '    unsigned char* registration = get_rec(pool->reg);')
    trocar('if (knockout || config->active == BRREG_TABLE) {',
           'if (!ec_fonte(pool->reg) && (knockout || config->active == BRREG_TABLE)) {')
    a='br_count(rows, pool->count, &pool->reg, 1, year, 0, 0, 0, 1);\n    br_sort(rows, pool->count);'
    trocar(a,'if (ec_fonte(pool->reg)) {\n'
           '      if (!ec_ativo(pool->source,year) || !ec_ordem(rows,pool->count,pool->source,pool->reg,year)) return 0;\n'
           '    } else {\n      '+a.replace('\n    ','\n      ')+'\n    }')
    trocar('for (unsigned i = 0; i < br_state_pool_count; i++) ids[br_state_pools[i].reg] = 1;',
           'for (unsigned i = 0; i < br_state_pool_count; i++) {\n'
           '    if (br_state_pools[i].reg >= capacity) return 0;\n    ids[br_state_pools[i].reg] = 1;\n  }')
    pos='static void br_state_pool_tick(int year, int day)'
    trocar(pos,'''/* -1: another format; 0: an incomplete edition; positive: complete, with real team handles. */
__declspec(dllexport) int fl26_swiss_ec_table(uint16_t reg, int year, uint32_t* out, uint8_t* played, int capacity)
{
    if (!ec_ativo(reg,year)) return -1;
    const uint16_t fases_a[]={7168,9216,11264}, fases_b[]={13312,15360};
    const uint16_t* fases=reg==224 ? fases_a : fases_b;
    const int n=reg==224 ? 16 : 12, grupos=reg==224 ? 3 : 2;
    if (!br_state_pool_for(fases[0])) return -1;
    if (!out || !played || capacity<n) return 0;
    int concluidos=0;
    if (br_reg_matches(reg,year,&concluidos)!=n*(n-1) || concluidos!=n*(n-1)) return 0;
    unsigned char* rec=get_rec(reg);
    if (!rec || rec_count(rec)!=n) return 0;
    uint32_t handles[16];uint8_t jogos[16];unsigned pos=0, usados=0;
    for(int i=0;i<grupos;i++) {
        uint32_t ids[6];
        const br_state_pool_t* pool=br_state_pool_for(fases[i]);
        if (!pool || pool->source!=reg || fl26_swiss_brstate_pool_order(fases[i],year,ids,6)!=pool->count) return 0;
        for(unsigned j=0;j<pool->count;j++) {
            int k=0;
            while(k<n && rec_clubs(rec)[k]>>14!=ids[j]) k++;
            if(k==n || (usados&(1u<<k)) || pos>=n) return 0;
            usados|=1u<<k; handles[pos]=rec_clubs(rec)[k];
            jogos[pos++]=(uint8_t)(2*(n-1)+pool->games);
        }
    }
    if(pos!=n)return 0;
    memcpy(out,handles,n*sizeof *out);memcpy(played,jogos,n);
    return n;
}

'''+pos)
    p.write_text(s,'utf8')
    shutil.copyfile(Path(__file__).with_name('equador.h'),fonte/'equador.h')
