#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned char *reg_test(uint16_t),*round_test(uint16_t,uint32_t),*match_test(uint16_t),*matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int year_test=2026,day_test;
static unsigned dates[128],total,inscricoes;
static unsigned char* block_test;
static void lista(uint16_t,const uint32_t*,unsigned);
static char lamb_criar(void*,void*,uint64_t,uint64_t,uint64_t,uint64_t);
static char lamb_agendar(void*,uint64_t,uint64_t);
#include "fl26swiss.c"

static const uint16_t rids[]={63130,63131,63132,63014,63015,63133};
static unsigned char regs[6][0x314],rounds[2][0x210],rounds_ay[4][0x210],matches[128][MATCH_STRIDE];
static uint16_t rid_lote;
static unsigned char reg_lote[0x314];
static uint16_t rid_chave;
static unsigned char rounds_lote[BRREG_PHASES][0x210];
static uint32_t campo_callao[16];
#ifdef PE_PROVINCIAL_DIRETA
static unsigned char reg_bongara[0x314],reg_mendoza[0x314],reg_nasca[0x314],reg_ica[0x314],reg_luya[0x314];
#ifdef PE_HUANUCO_PROVINCIAL
static unsigned char reg_huanuco[0x314];
static uint32_t campo_huanuco[24];
#endif
static uint32_t campo_nasca[11],campo_ica[12];
#endif
#ifdef PE_GRUPOS_SEQUENCIAIS
static unsigned char regs_sequencia[8][0x314];
static unsigned char kd_sequencia[8][BRREG_PHASES][0x210];
#endif
#ifdef PE_VAGAS_LOCAIS
static uint32_t campo_amazonas[12];
static uint32_t campo_bagua[6];
#endif
#ifdef PE_AMAZONAS_POSICOES
static unsigned char reg_amazonas[0x314];
#endif
#ifdef BRREG_FINAL_FEED
static uint16_t rid_liga_local;
static unsigned char reg_liga_local[0x314];
#endif
#ifdef PE_TACNA_CID
static unsigned char grupo_ta[0x314],final_ta[0x314];
static unsigned agendado;
static void final(uint16_t,unsigned,uint32_t,uint32_t,int);
#endif
static unsigned char* reg_test(uint16_t r)
{
  for (unsigned i=0;i<6;i++) if (rids[i]==r) return regs[i];
  if (r==rid_lote) return reg_lote;
#ifdef PE_PROVINCIAL_DIRETA
  if (r==63042) return reg_bongara;
  if (r==63056) return reg_mendoza;
  if (r==63076) return reg_nasca;
  if (r==63024) return reg_ica;
  if (r==63072) return reg_luya;
#ifdef PE_HUANUCO_PROVINCIAL
  if (r==63041) return reg_huanuco;
#endif
#endif
#ifdef PE_AMAZONAS_POSICOES
  if (r==63023) return reg_amazonas;
#endif
#ifdef PE_GRUPOS_SEQUENCIAIS
  if (r>=63049 && r<63057) return regs_sequencia[r-63049];
#endif
#ifdef BRREG_FINAL_FEED
  if (r==rid_liga_local) return reg_liga_local;
#endif
#ifdef PE_TACNA_CID
  if (r==PE_TACNA_GRUPO) return grupo_ta;
  if (r==PE_TACNA_FINAL) return final_ta;
#endif
  return NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  if (r==64040 && k==54) return rounds[0];
  if (r==64039 && k>=50 && k<=53) return rounds_ay[k-50];
#ifdef PE_GRUPOS_SEQUENCIAIS
  if (r>=64073 && r<64081)
    for (unsigned i=0;i<BRREG_PHASES;i++) if (k==brreg_kind[i]) return kd_sequencia[r-64073][i];
#endif
  if (r==rid_chave)
    for (unsigned i=0;i<BRREG_PHASES;i++) if (k==brreg_kind[i]) return rounds_lote[i];
  return NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=total?matches[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=total;return matches[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
#ifdef PE_TACNA_CID
  assert(r==PE_TACNA_FINAL && k==54 && n==1 && a==234 && b==0);
  assert(f[0]>>14==79148 && f[1]>>14==79145);
  agendado++;
  final(r,k,f[0]>>14,f[1]>>14,1);
  return 1;
#else
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
#endif
}
static void lista(uint16_t r,const uint32_t* h,unsigned n)
{
  assert(n==rec_count(reg_test(r)));
  memcpy(rec_clubs(reg_test(r)),h,n*sizeof *h);
  inscricoes++;
}
static unsigned ler(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned jogo(uint16_t r,unsigned kind,unsigned x,uint32_t a,uint32_t b)
{
  unsigned id=++total;
  unsigned char* m=matches[id];assert(id<128);
  *(uint32_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=kind;m[7]=0x40;*(uint16_t*)(m+8)=year_test;
  dates[id]=day_test;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;m[0x1c]=x;
  return id;
}
static void turno(unsigned i)
{
  for (unsigned j=0;j<rec_count(regs[i]);j++) for (unsigned k=j+1;k<rec_count(regs[i]);k++)
    jogo(rids[i],0,1,rec_clubs(regs[i])[j],rec_clubs(regs[i])[k]);
}
static void final(uint16_t r,unsigned kind,uint32_t a,uint32_t b,int pen)
{
  unsigned char* round=round_test(r,kind);assert(round!=NULL);
  *(uint16_t*)round=r;round[0x204]=1;
  uint32_t* s=ko_slot(round,0);
  s[0]=a<<14;s[1]=b<<14;s[3]=0;
  uint16_t* ids=(uint16_t*)(s+2);
  ids[0]=jogo(r,kind,!pen,s[0],s[1]);ids[1]=0xffff;
  if (pen) {matches[ids[0]][0x1e]=4;matches[ids[0]][0x21]=2;}
}
#ifdef PE_TACNA_CID
static void tacna(void)
{
  const unsigned quantidade[]={6,6};
  uint32_t v[22]={PE_TACNA_PRELIM,BRGRID_RETURN|6,2,6};
  for (unsigned f=0;f<2;f++) {
    total=0;memset(rounds[0],0,sizeof rounds[0]);
    if (!f) {
      *(uint32_t*)(final_ta+0x80)=PE_TACNA_CID;
      *(uint32_t*)(grupo_ta+0x308)=4u<<16;
    }
    for (unsigned i=0;i<quantidade[f];i++) {
      uint32_t a=ler(),b=ler(),x=ler(),y=ler();
      const unsigned dia=ler();
      day_test=dia;
      if (!f) {v[4+3*i]=i/3+1;v[5+3*i]=a;v[6+3*i]=b;}
      unsigned j=jogo(f?PE_TACNA_GRUPO:PE_TACNA_PRELIM,0,x,a<<14,b<<14);
      matches[j][0x1f]=y;
    }
    if (!f) {
      assert(fl26_swiss_brgrid(v,22)==6);
      day_test=206;pe_tacna_tick(2026,206);
      const brgrid_t* g=brreg_grid(PE_TACNA_GRUPO,4);
      assert(g && g->count==6 && g->rounds==3 && inscricoes==5);
      const uint32_t* inscritos=rec_clubs(grupo_ta);
      assert(inscritos[0]>>14==79145 && inscritos[2]>>14==79148);
    } else {
      day_test=234;pe_tacna_tick(2026,234);assert(agendado==1);
      pe_tacna_tick(2026,234);assert(agendado==1);
      uint32_t potes[4];
      assert(fl26_swiss_peru_etapa_fechamento(2026,63014,potes,4)==2 && potes[0]==79148 && potes[1]==79145);
      matches[total][0x1e]=2;matches[total][0x21]=4;
      assert(fl26_swiss_peru_etapa_fechamento(2026,63014,potes,4)==2 && potes[0]==79145 && potes[1]==79148);
    }
  }
}

static void ayacucho(const uint32_t* clubes)
{
  total=0;memset(rounds_ay,0,sizeof rounds_ay);
  uint32_t cfg[90];unsigned n=ler();assert(n<=90);
  for (unsigned i=0;i<n;i++) cfg[i]=ler();
  assert(fl26_swiss_brregional(cfg,n)==4);
  const brreg_t* c=brreg;
  for (unsigned i=0;i<18;i++) rec_clubs(regs[4])[i]=clubes[i]<<14;
  for (unsigned i=0;i<18;i++) {
    unsigned a=ler(),b=ler(),x=ler(),y=ler();
    unsigned j=jogo(63015,0,x,clubes[a-1]<<14,clubes[b-1]<<14);
    matches[j][0x1f]=y;
  }
  br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE],ordem[BRREG_GROUP_SIZE];
  assert(brreg_tables(c,2026,grupos,ordem));
  for (unsigned i=0;i<18;i++) assert(grupos[0][i].club>>14==clubes[i]);
  uint32_t vencedores[8]={0},perdedores[8]={0};
  for (unsigned f=0;f<4;f++) {
    unsigned kind=brreg_phase_kind(c,f);
    unsigned char* r=round_test(64039,kind);
    const brreg_phase_t* fase=c->phases+f;
    *(uint16_t*)r=64039;r[0x204]=fase->count;
    for (unsigned i=0;i<fase->count;i++) {
      unsigned a=ler(),b=ler(),x=ler(),y=ler(),z=ler(),w=ler(),p=ler(),q=ler();
      uint32_t h=clubes[a-1]<<14,l=clubes[b-1]<<14;
      uint32_t s0=brreg_seed(fase->ref[i][0],c,grupos,ordem,NULL,vencedores,perdedores);
      uint32_t s1=brreg_seed(fase->ref[i][1],c,grupos,ordem,NULL,vencedores,perdedores);
      assert((h==s0 && l==s1) || (h==s1 && l==s0));
      uint32_t* slot=ko_slot(r,i);slot[0]=h;slot[1]=l;slot[3]=i<<22;
      uint16_t* ids=(uint16_t*)(slot+2);
      unsigned j=jogo(64039,kind,x,h,l);matches[j][0x1f]=y;ids[0]=j;ids[1]=0xffff;
      if (fase->second) {
        j=jogo(64039,kind,z,l,h);matches[j][0x1f]=w;
        matches[j][0x1e]=p;matches[j][0x21]=q;ids[1]=j;
      }
    }
    assert(brreg_results(c,f,vencedores,perdedores));
  }
  uint32_t potes[4];
  assert(total==47 && fl26_swiss_peru_etapa_fechamento(2026,63015,potes,4)==2 &&
         potes[0]==79136 && potes[1]==79127);
  puts("Ayacucho: tabela de 18, 47 jogos e quatro mata-matas com penaltis, ate Por la Santa e Patibamba.");
}

static void tabela_departamental(void)
{
  unsigned ncfg=ler();uint32_t cfg[8+BRREG_GROUPS+BRREG_GROUP_SIZE+BRREG_PHASES*(3+2*BRREG_TIES)];
  assert(ncfg<=sizeof cfg/sizeof *cfg);
  for (unsigned i=0;i<ncfg;i++) cfg[i]=ler();
  uint32_t rota[16],campo[32],out[4];
  unsigned largura_rota=11;
  for (unsigned i=0;i<11;i++) rota[i]=ler();
#ifdef PE_HUANUCO_PROVINCIAL
  if (rota[3]==63082) {
    largura_rota=13;
    rota[11]=ler();rota[12]=ler();
    unsigned terceiro=rota[12];rota[12]=rota[11];
    assert(!fl26_swiss_peru_etapa(rota,largura_rota));
    rota[12]=terceiro;
  }
#endif
#ifdef PE_GRUPOS_FINAIS
  if (rota[2]==PE_GRUPOS) {
    largura_rota=rota[1]==PE_DISTRITAL?16:15;
    for (unsigned i=11;i<largura_rota;i++) rota[i]=ler();
    assert(!fl26_swiss_peru_etapa(rota,14));
    uint32_t ult=rota[14];rota[14]=rota[13];
    assert(!fl26_swiss_peru_etapa(rota,largura_rota));
    rota[14]=ult;
  }
#endif
#ifdef PE_VAGAS_LOCAIS
  if ((rota[1]!=PE_DEPARTAMENTAL && rota[2]==PE_FINAL) || rota[3]==63074) {
    largura_rota=12;
    rota[11]=ler();
    unsigned seg=rota[11];rota[11]=rota[8];
    assert(!fl26_swiss_peru_etapa(rota,12));
    rota[11]=seg;
  }
#endif
  unsigned n=rota[6],jogos=rota[5];assert(n<=32 && jogos<128);
  rid_lote=rota[3];total=0;
  assert(fl26_swiss_peru_etapa(rota,largura_rota)==(int)largura_rota);
  *(uint32_t*)(reg_lote+0x308)=n<<16;
  for (unsigned i=0;i<n;i++) {
    campo[i]=ler();rec_clubs(reg_lote)[i]=campo[i]<<14;
  }
#ifdef PE_PROVINCIAL_DIRETA
  if (rid_lote==63076) memcpy(campo_nasca,campo,sizeof campo_nasca);
  if (rid_lote==63024) memcpy(campo_ica,campo,sizeof campo_ica);
#ifdef PE_HUANUCO_PROVINCIAL
  if (rid_lote==63041) memcpy(campo_huanuco,campo,sizeof campo_huanuco);
#endif
#endif
  assert(!fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4));
  if (ncfg) {
    if (rid_lote==63019 && n==16) memcpy(campo_callao,campo,sizeof campo_callao);
#ifdef PE_VAGAS_LOCAIS
    if (rid_lote==63023 && n==12) memcpy(campo_amazonas,campo,sizeof campo_amazonas);
    if (rid_lote==63055 && n==6) memcpy(campo_bagua,campo,sizeof campo_bagua);
#endif
    rid_chave=cfg[1];memset(rounds_lote,0,sizeof rounds_lote);
#if BRREG_TIES == 16
    if (cfg[6]==1 && (cfg[9+n+2]&255)==16) {
      unsigned i=9+n+2,shape=cfg[i];
      cfg[i]=(shape&~255u)|17;
      assert(!fl26_swiss_brregional(cfg,ncfg));
      cfg[i]=shape;
      uint32_t grupos_max[45]={63056,64080,2026,2,175,24,8,1};
      for (unsigned g=0;g<8;g++) {
        grupos_max[8+4*g]=3;
        memcpy(grupos_max+9+4*g,campo+3*g,3*sizeof *campo);
      }
      grupos_max[40]=200;grupos_max[42]=1;grupos_max[43]=1;grupos_max[44]=257;
      assert(fl26_swiss_brregional(grupos_max,45)==1);
      grupos_max[6]=9;
      assert(!fl26_swiss_brregional(grupos_max,45));
      brreg_count--;
      puts("Registrador peruano: 16 series e oito grupos; recusa 17 series e nove grupos.");
    }
#endif
#ifdef BRREG_SECOND_MASK
    if (rid_lote==63044) {
      unsigned p=8;
      for (unsigned g=0;g<cfg[6];g++) p+=cfg[p]+1;
      unsigned ref=cfg[p+6];
      assert(ref==(BRREG_SECOND_MASK|3u));
      cfg[p+6]=BRREG_SECOND_MASK|5u;
      assert(!fl26_swiss_brregional(cfg,ncfg));
      cfg[p+6]=ref;
    }
#endif
    assert(fl26_swiss_brregional(cfg,ncfg)==(int)(cfg[7]?cfg[7]:1));
    const brreg_t* c=brreg+brreg_count-1;
    if (c->nphases) assert(brreg_owns_bracket(rid_chave,2026) && !brreg_owns_bracket(rid_chave,2027));
    if (c->games) {
#ifdef PE_AMAZONAS_POSICOES
      if (rid_lote==63023) {
        uint32_t grade[4+3*12];
        assert(c->games==12);
        for (unsigned i=0;i<sizeof grade/sizeof *grade;i++) grade[i]=ler();
        assert(fl26_swiss_brgrid(grade,sizeof grade/sizeof *grade)==12);
        memcpy(reg_amazonas,reg_lote,sizeof reg_amazonas);
      } else
#endif
#ifdef PE_FINAIS_DISTRITAIS
      if ((rota[1]==PE_DISTRITAL && rid_lote!=63059) || rid_lote==63055) {
        uint32_t grade[4+3*30];assert(c->games==(rid_lote==63057?6:rid_lote==63055?12:30));
        unsigned n_grade=4+3*c->games;
        for (unsigned i=0;i<n_grade;i++) grade[i]=ler();
        assert(fl26_swiss_brgrid(grade,n_grade)==c->games);
      } else
#endif
      {
      brgrid_t* g=brgrid+brgrid_count++;
      *g=(brgrid_t){.reg=rid_lote,.clubs=n,.flags=BRGRID_REPLACE};
      memcpy(g->ids,campo,n*sizeof *campo);
      }
      for (unsigned i=0;i<c->games;i++) {
        unsigned a=ler(),b=ler(),x=ler(),y=ler();
        unsigned j=jogo(rid_lote,0,x,a<<14,b<<14);matches[j][0x1f]=y;
      }
    }
    br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE],ordem[BRREG_GROUP_SIZE];
    br_row_t metades[2][BRREG_GROUP_SIZE];
    assert(brreg_tables(c,2026,grupos,ordem));
#ifdef BRREG_SECOND_MASK
    if (rid_lote==63044) {
      unsigned ref=BRREG_SECOND_MASK|3u;
      assert(brreg_seed(ref,c,grupos,ordem,NULL,NULL,NULL)>>14==campo[0]);
      br_row_t anterior=grupos[0][1];
      grupos[0][1].pts=0;
      assert(brreg_seed(ref,c,grupos,ordem,NULL,NULL,NULL)==grupos[1][1].club);
      grupos[0][1]=anterior;
    }
#endif
#ifdef PE_FINAIS_DISTRITAIS
    if (rid_lote==63043) {
      assert(brreg_half_tables(c,metades));
      assert(metades[0][0].club>>14==campo[0] && metades[1][0].club>>14==campo[1]);
    }
#endif
    uint32_t vencedores[BRREG_TIES]={0},perdedores[BRREG_TIES]={0};
    for (unsigned f=0;f<c->nphases;f++) {
      unsigned kind=brreg_phase_kind(c,f);
      unsigned char* r=round_test(rid_chave,kind);
      const brreg_phase_t* fase=c->phases+f;
      *(uint16_t*)r=rid_chave;r[0x204]=fase->count;
      for (unsigned i=0;i<fase->count;i++) {
        unsigned a=ler(),b=ler(),x=ler(),y=ler(),p=ler(),q=ler();
        uint32_t h=a<<14,l=b<<14;
        uint32_t s0=brreg_seed(fase->ref[i][0],c,grupos,ordem,metades,vencedores,perdedores);
        uint32_t s1=brreg_seed(fase->ref[i][1],c,grupos,ordem,metades,vencedores,perdedores);
        if (fase->flags & BRREG_FIXED_HOME) {
          if (h!=(fase->second?s1:s0) || l!=(fase->second?s0:s1))
            fprintf(stderr,"RID %u, fase %u, serie %u: %u/%u contra %u/%u.\n",rid_lote,f+1,i+1,
                    h>>14,l>>14,(fase->second?s1:s0)>>14,(fase->second?s0:s1)>>14);
          assert(h==(fase->second?s1:s0) && l==(fase->second?s0:s1));
        } else assert((h==s0 && l==s1) || (h==s1 && l==s0));
        uint32_t* slot=ko_slot(r,i);slot[0]=h;slot[1]=l;slot[3]=i<<22;
        uint16_t* ids=(uint16_t*)(slot+2);
        unsigned j=jogo(rid_chave,kind,x,h,l);matches[j][0x1f]=y;ids[0]=j;ids[1]=0xffff;
        matches[j][0x1e]=p;matches[j][0x21]=q;
        if (fase->second) {
          a=ler();b=ler();x=ler();y=ler();p=ler();q=ler();assert((a<<14)==l && (b<<14)==h);
          j=jogo(rid_chave,kind,x,l,h);matches[j][0x1f]=y;ids[1]=j;
          matches[j][0x1e]=p;matches[j][0x21]=q;
        }
      }
      assert(brreg_results(c,f,vencedores,perdedores));
    }
#ifdef BRREG_FINAL_FEED
      if (pe_local_liga_final(rota[2])) {
        unsigned qtd=rota[5],largura=qtd==3?3:4,rodadas=qtd==12?6:3,preliminar=total;
        assert(qtd==3 || qtd==6 || qtd==12);
        unsigned datas_liga[8],grade[40],ng=4+3*qtd;
        for (unsigned i=0;i<2+rodadas;i++) datas_liga[i]=ler();
        for (unsigned i=0;i<ng;i++) grade[i]=ler();
        rid_liga_local=rota[4];
        *(uint32_t*)(reg_liga_local+0x308)=largura<<16;
        assert(fl26_swiss_br_dates(datas_liga,2+rodadas)==1);
        assert(fl26_swiss_brgrid(grade,ng)==(int)qtd);
        const pe_local_t* local=pe_locais+pe_local_n-1;
        unsigned antes=inscricoes,abertura=datas_liga[2];
        assert(pe_local_prazo_preliminar(rid_lote,2026)==abertura &&
               pe_local_prazo_preliminar(rid_lote,2027)==0);
        pe_local_abrir_liga_final(local,2025,abertura);
        pe_local_abrir_liga_final(local,2026,abertura-4);
        assert(inscricoes==antes);
        matches[preliminar][7]=0;
        pe_local_abrir_liga_final(local,2026,abertura);
        assert(inscricoes==antes);
        matches[preliminar][7]=0x40;
        pe_local_abrir_liga_final(local,2026,abertura);
        assert(inscricoes==antes+1);
        const brgrid_t* modelo=brreg_grid(rid_liga_local,largura);
        assert(modelo);
        for (unsigned i=0;i<largura;i++) assert(rec_clubs(reg_liga_local)[i]>>14==modelo->ids[i]);
        for (unsigned i=0;i<qtd;i++) {
          unsigned a=ler(),b=ler(),x=ler(),y=ler();
          assert(a==grade[5+3*i] && b==grade[6+3*i]);
          unsigned j=jogo(rid_liga_local,0,x,a<<14,b<<14);matches[j][0x1f]=y;
        }
#ifdef PE_HUANUCO_PROVINCIAL
        if (rid_lote==63082) {
          assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==3 &&
                 out[0]==79106 && out[1]==80036 && out[2]==80037);
          brreg_t* p=NULL;
          for (int i=0;i<brreg_count;i++) if (brreg[i].league==63041) p=brreg+i;
          assert(p && p->group_sizes[0]==24);
          *(uint32_t*)(reg_huanuco+0x308)=24u<<16;
          for (unsigned i=0;i<24;i++) rec_clubs(reg_huanuco)[i]=campo_huanuco[i]<<14;
          day_test=166;
          assert(pe_local_direta(p,2026));
          uint32_t huachog=*(uint32_t*)(matches[total]+0x18)>>14;
          matches[total][0x1c]=0;matches[total][0x1f]=5;
          assert(pe_local_direta(p,2026) && p->ids[0][4]==huachog &&
                 p->ids[0][0]==79106 && p->ids[0][3]==80036 && p->ids[0][5]==campo_huanuco[5]);
          rec_clubs(reg_huanuco)[4]=80037u<<14;
          assert(pe_local_direta(p,2026) && rec_clubs(reg_huanuco)[4]>>14==huachog);
          matches[total][7]=0;
          assert(!pe_local_direta(p,2026));
          day_test=251;
          puts("Huánuco: 44 partidas, 3 vagas departamentais, terceiro classificado alternativo e recarga.");
          return;
        }
#endif
        assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==2 &&
               out[0]==campo[0] && out[1]==campo[1]);
        for (unsigned i=preliminar+1;i<=total;i++) {
          unsigned a=*(uint32_t*)(matches[i]+0x14)>>14,b=*(uint32_t*)(matches[i]+0x18)>>14;
          if (a!=campo[0] && a!=campo[1] && b!=campo[0] && b!=campo[1]) continue;
          matches[i][0x1c]=a==campo[1] || (a==campo[0] && b!=campo[1])?3:0;
          matches[i][0x1f]=b==campo[1] || (b==campo[0] && a!=campo[1])?3:0;
        }
#ifdef PE_VAGAS_LOCAIS
        if (rid_lote==63059) {
          assert(out[2]==campo[7] && out[3]==campo[4]);
          uint32_t inscritos[6];memcpy(inscritos,campo_bagua,sizeof inscritos);
          day_test=113;
          assert(pe_local_compor(2026,rota[7],inscritos,6)==1 &&
                 inscritos[4]==campo[1] && inscritos[0]==campo[0] && inscritos[1]==campo_bagua[1]);
#ifdef PE_BAGUA_POSICOES
          uint32_t times[6];
          for (unsigned i=0;i<6;i++) times[i]=inscritos[i]<<14;
          brreg_t* bagua=pe_group_config(63055,2026);
          assert(bagua && bagua->ids[0][0]==campo_bagua[0] && bagua->ids[1][1]==campo_bagua[4]);
          const brgrid_t* grade_bagua=brreg_grid(63055,6);
          assert(grade_bagua);
          const brgrid_t grade_referencia=*grade_bagua;
          assert(pe_local_grade_bagua(times,2026) && bagua->ids[0][0]==campo[0] &&
                 bagua->ids[1][1]==campo[1] && grade_bagua->ids[0]==campo[0]);
          memcpy(bagua->ids,bagua->init_ids,sizeof bagua->ids);
          *(brgrid_t*)grade_bagua=grade_referencia;
          assert(pe_local_grade_bagua(times,2026) && bagua->ids[0][0]==campo[0]);
#endif
          matches[total][7]=0;
          assert(pe_local_compor(2026,rota[7],inscritos,6)==-1);
          matches[total][7]=0x40;
          puts("Copallin: dois grupos, quadrangular, dois descensos e duas vagas relidas em Bagua.");
          day_test=251;
          return;
        }
#endif
        uint32_t nacional[50];memcpy(nacional,cperu_ids,sizeof nacional);
        day_test=251;
        assert(pe_local_compor(2026,PE_LOCAL_NACIONAL,nacional,50)==1 &&
               nacional[rota[8]]==campo[1] && nacional[pe_local_potes[rota[8]]-1]==campo[0]);
        total=preliminar;
        unsigned a=*(uint32_t*)(matches[preliminar]+0x14)>>14;
        unsigned b=*(uint32_t*)(matches[preliminar]+0x18)>>14;
#ifdef PE_GRUPOS_FINAIS
        if (rota[2]==PE_GRUPOS) {
#ifdef BRREG_OPTIONAL_GROUP
          if (c->nphases) {
            matches[preliminar][0x1c]=9;matches[preliminar][0x1f]=0;
            pe_local_abrir_liga_final(local,2026,abertura);
            assert(inscricoes==antes+2 && rec_clubs(reg_liga_local)[3]==a<<14);
            total--;
            for (unsigned j=1;j<=total;j++) {
              unsigned h=*(uint32_t*)(matches[j]+0x14)>>14,l=*(uint32_t*)(matches[j]+0x18)>>14;
              if (h==b && l==a) {
                matches[j][0x1c]=0;matches[j][0x1f]=2;
              }
            }
            pe_local_abrir_liga_final(local,2026,abertura);
            assert(inscricoes==antes+3 && rec_clubs(reg_liga_local)[3]==a<<14);
            printf("Liga %u: desempate opcional, campanha sem desempate, quadrangular e potes.\n",rid_lote);
            return;
          }
#endif
          matches[preliminar][0x1c]=0;matches[preliminar][0x1f]=9;
          pe_local_abrir_liga_final(local,2026,abertura);
          const brgrid_t* nova=brreg_grid(rid_liga_local,largura);
          assert(inscricoes==antes+2 && nova && nova->ids[2]==b &&
                 rec_clubs(reg_liga_local)[2]==b<<14);
          printf("Liga %u: %u jogos nos grupos, %u no quadrangular, campo alternativo e potes.\n",
                 rid_lote,preliminar,qtd);
          return;
        }
#endif
        unsigned ultimo=rec_clubs(reg_liga_local)[largura-1]>>14;
        assert(a==ultimo || b==ultimo);
        unsigned classificado=a==ultimo?b:a;
        matches[preliminar][0x1c]=a==classificado?32:0;matches[preliminar][0x1f]=b==classificado?32:0;
        pe_local_abrir_liga_final(local,2026,abertura);
        const brgrid_t* nova=brreg_grid(rid_liga_local,largura);
        assert(inscricoes==antes+2 && rec_clubs(reg_liga_local)[largura-1]==classificado<<14 &&
               nova && nova->ids[largura-1]==classificado);
        printf("Liga %u: %u series, %u jogos, campo alternativo, potes e fase incompleta.\n",
               rid_lote,largura,qtd);
        return;
      }
#endif
    assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==2 &&
           out[0]==campo[0] && out[1]==campo[1]);
    unsigned mandante=*(uint32_t*)(matches[total]+0x14)>>14;
    assert(mandante==campo[0] || mandante==campo[1]);
    if (rid_lote==63077) {
      assert(total==6 && mandante==campo[1] && matches[total][0x1e]==2 && matches[total][0x21]==4);
      matches[total][0x1e]=4;
      matches[total][0x21]=2;
    } else matches[total][mandante==campo[1]?0x1c:0x1f]=5;
    assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==2 &&
           out[0]==campo[1] && out[1]==campo[0]);
#ifdef PE_VAGAS_LOCAIS
#ifdef PE_PROVINCIAL_DIRETA
    if (rid_lote==63076) {
      assert(rota[7]==63024 && rota[8]==9 && rota[11]==2);
      brreg_t* ica=NULL;
      for (int i=0;i<brreg_count;i++) if (brreg[i].league==63024) ica=brreg+i;
      assert(ica && ica->group_sizes[0]==12);
      *(uint32_t*)(reg_ica+0x308)=12u<<16;
      for (unsigned i=0;i<12;i++) rec_clubs(reg_ica)[i]=campo_ica[i]<<14;
      day_test=190;
      unsigned antes=inscricoes;
      assert(pe_local_direta(ica,2026) && inscricoes==antes+1);
      for (unsigned i=0;i<12;i++) {
        unsigned esperado=i==9?campo[1]:i==2?campo[0]:campo_ica[i];
        assert(rec_clubs(reg_ica)[i]==esperado<<14);
      }
      assert(pe_local_direta(ica,2026) && inscricoes==antes+1);
      matches[total][7]=0;
      assert(!pe_local_direta(ica,2026) && inscricoes==antes+1);
      matches[total][7]=0x40;
      day_test=251;
      puts("Nasca provincial: 23 jogos e duas vagas mudam a chave de Ica, com releitura.");
      return;
    }
    if (rid_lote==63057) {
      brreg_t* prov=NULL;
      for (int i=0;i<brreg_count;i++) if (brreg[i].league==rota[7]) prov=brreg+i;
      assert(prov && out[2]==campo[4] && out[3]==campo[5]);
      *(uint32_t*)(reg_bongara+0x308)=5u<<16;
      for (unsigned j=0;j<5;j++) rec_clubs(reg_bongara)[j]=prov->init_ids[0][j]<<14;
      day_test=129;
      unsigned antes=inscricoes;
      assert(pe_local_direta(prov,2026) && inscricoes==antes+1 &&
             prov->ids[0][4]==campo[1] && prov->ids[0][0]==campo[0] &&
             rec_clubs(reg_bongara)[2]==prov->init_ids[0][2]<<14);
      memcpy(prov->ids,prov->init_ids,sizeof prov->ids);
      assert(pe_local_direta(prov,2026) && inscricoes==antes+1 && prov->ids[0][4]==campo[1]);
      matches[total][7]=0;
      assert(!pe_local_direta(prov,2026) && inscricoes==antes+1);
      matches[total][7]=0x40;
      total=0;
      memcpy(prov->ids,prov->init_ids,sizeof prov->ids);
      assert(pe_local_direta(prov,2026) && inscricoes==antes+1 && prov->ids[0][4]==campo[1]);
      puts("Jazan: dois grupos, final nos penaltis, dois descensos e inscricao de Bongara relida.");
      day_test=251;
      return;
    }
#endif
    if (rota[1]!=PE_DEPARTAMENTAL) {
      assert(rota[7]==63023 && campo_amazonas[rota[8]]==campo[0] && campo_amazonas[rota[11]]==campo[1]);
      if (rota[1]==PE_DISTRITAL) assert(out[2]==campo[4] && out[3]==campo[5]);
      uint32_t inscritos[12];memcpy(inscritos,campo_amazonas,sizeof inscritos);
      day_test=171;
      assert(pe_local_compor(2026,rota[7],inscritos,12)==1 &&
             inscritos[rota[8]]==campo[1] && inscritos[rota[11]]==campo[0] &&
             inscritos[rid_lote==63077?5:6]==campo_amazonas[rid_lote==63077?5:6]);
#ifdef PE_AMAZONAS_POSICOES
      if (rid_lote==63077) {
        brreg_t* amazonas=pe_group_config(63023,2026);
        assert(amazonas);
        brgrid_t* grade=(brgrid_t*)brreg_grid(63023,12);
        assert(grade && grade->count==12);
        brgrid_t grade_base=*grade;
        brreg_t cfg_base=*amazonas;
        pe_local_tick(2026,171);
        assert(grade->ids[grade->pairs[0].away]==campo[1] &&
               amazonas->ids[0][2]==campo[0] && amazonas->ids[0][4]==campo[1]);
        for (unsigned i=0;i<12;i++) assert(rec_clubs(reg_amazonas)[i]==inscritos[i]<<14);
        unsigned jogo_am=jogo(63023,0,4,campo_amazonas[2]<<14,campo[1]<<14);
        *grade=grade_base;
        *amazonas=cfg_base;
        pe_local_tick(2026,190);
        assert(grade->ids[grade->pairs[0].away]==campo[1] &&
               amazonas->ids[0][2]==campo[0] && amazonas->ids[0][4]==campo[1] &&
               matches[jogo_am][0x1c]==4);
        total--;
      }
#endif
      unsigned n_jogos=total;
      matches[total][7]=0;
      assert(pe_local_compor(2026,rota[7],inscritos,12)==-1);
      matches[total][7]=0x40;total=0;
      assert(pe_local_compor(2026,rota[7],inscritos,12)==0);
      total=n_jogos;
      if (rid_lote==63055)
        puts("Bagua: dois grupos, final nos penaltis e duas vagas na abertura de Amazonas.");
      else if (rid_lote==63056)
        puts("Rodriguez de Mendoza: final em ida e volta e duas vagas na abertura de Amazonas.");
      else if (rid_lote==63072)
        puts("Luya: final em ida e volta, mandos alternativos em Amazonas e duas vagas preservadas.");
      else if (rid_lote==63077)
        puts("Utcubamba: seis jogos e dois desfechos nos penaltis para as vagas de Amazonas.");
      else if (rota[1]==PE_PROVINCIAL)
        puts("Bongara: nove jogos, duas vagas provinciais nao adjacentes e recarga da abertura de Amazonas.");
      else
        puts("Chachapoyas: Apertura, Clausura, final, dois descensos e duas vagas com dispensa provincial.");
      day_test=251;
      return;
    }
#endif
    uint32_t nacional[50];memcpy(nacional,cperu_ids,sizeof nacional);
    day_test=251;
    assert(pe_local_compor(2026,PE_LOCAL_NACIONAL,nacional,50)==1 &&
           nacional[rota[8]]==campo[1] && nacional[pe_local_potes[rota[8]]-1]==campo[0]);
#ifdef BRREG_BEST_LOSER
      if (rid_lote==63024) {
        assert(brreg_results(c,0,vencedores,perdedores));
        assert(brreg_seed(BRREG_BEST_LOSER|2,c,grupos,ordem,NULL,vencedores,perdedores)>>14==79927);
        matches[4][0x1c]=4;
        assert(brreg_results(c,0,vencedores,perdedores));
        assert(brreg_seed(BRREG_BEST_LOSER|2,c,grupos,ordem,NULL,vencedores,perdedores)>>14==79934);
      }
#endif
    printf("Chave %u: %u jogos, final em %s e dois desfechos apurados.\n",
           rid_chave,total,c->phases[c->nphases-1].second?"ida e volta":"jogo único");
    return;
  }
  unsigned primeira=0,segunda=0;
  for (unsigned i=0;i<jogos;i++) {
    unsigned a=ler(),b=ler(),x=ler(),y=ler();
    unsigned j=jogo(rid_lote,0,x,a<<14,b<<14);matches[j][0x1f]=y;
    if (a==campo[0] && b==campo[1]) primeira=j;
    if (a==campo[1] && b==campo[0]) segunda=j;
  }
#ifdef PE_PROVINCIAL_DIRETA
  if (rid_lote==63081) {
    assert(rota[7]==63072 && rota[8]==0 && primeira);
    assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==2 &&
           out[0]==campo[0] && out[1]==campo[1] && out[2]==campo[n-2] && out[3]==campo[n-1]);
    brreg_t* prov=NULL;
    for (int i=0;i<brreg_count;i++) if (brreg[i].league==63072) prov=brreg+i;
    assert(prov && prov->group_sizes[0]==2);
    *(uint32_t*)(reg_luya+0x308)=2u<<16;
    day_test=148;
    for (unsigned i=0;i<2;i++) rec_clubs(reg_luya)[i]=campo[i]<<14;
    assert(pe_local_direta(prov,2026));
    matches[primeira][0x1c]=0;matches[primeira][0x1f]=5;
    assert(pe_local_direta(prov,2026) && prov->ids[0][0]==campo[1] && prov->ids[0][1]==campo[0]);
    rec_clubs(reg_luya)[0]=campo[0]<<14;rec_clubs(reg_luya)[1]=campo[1]<<14;
    assert(pe_local_direta(prov,2026) && rec_clubs(reg_luya)[0]==campo[1]<<14);
    matches[primeira][7]=0;
    assert(!pe_local_direta(prov,2026));
    day_test=251;
    puts("Lámud: 21 jogos, dois descensos de referência e troca das duas posições da final de Luya após recarga.");
    return;
  }
  if (rid_lote==63074 || rid_lote==63075) {
    int nasca=rid_lote==63074;
    assert(rota[7]==63076 && rota[8]==(nasca?0:8));
    assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==(nasca?2:1)
           && out[0]==campo[0] && out[2]==campo[n-2] && out[3]==campo[n-1]);
    if (nasca) assert(out[1]==campo[1] && rota[11]==10);
    brreg_t* prov=NULL;
    for (int i=0;i<brreg_count;i++) if (brreg[i].league==63076) prov=brreg+i;
    assert(prov && prov->group_sizes[0]==11);
    *(uint32_t*)(reg_nasca+0x308)=11u<<16;
    for (unsigned i=0;i<11;i++) rec_clubs(reg_nasca)[i]=campo_nasca[i]<<14;
    day_test=125;
    assert(pe_local_direta(prov,2026));
    unsigned alterar=nasca?(primeira?primeira:segunda):1;
    assert(alterar && alterar<=total);
    unsigned char* m=matches[alterar];
    uint8_t a=m[0x1c];m[0x1c]=m[0x1f];m[0x1f]=a;
    assert(pe_local_direta(prov,2026));
    for (unsigned i=0;i<11;i++) {
      unsigned esperado=i==rota[8]?campo[1]:nasca && i==10?campo[0]:campo_nasca[i];
      assert(rec_clubs(reg_nasca)[i]==esperado<<14);
    }
    m[7]=0;
    assert(!pe_local_direta(prov,2026));
    m[7]=0x40;
    day_test=251;
    printf("%s: %u jogos, vagas e descensos na abertura provincial.\n",nasca?"Nasca distrital":"Acari",jogos);
    return;
  }
  if (rid_lote==63058 || rid_lote==63073) {
    const unsigned vaga=rota[8];
    assert(vaga<2);
    assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==1 &&
           out[0]==campo[0] && out[2]==campo[n-2] && out[3]==campo[n-1] && primeira);
    brreg_t* prov=NULL;
    for (int i=0;i<brreg_count;i++) if (brreg[i].league==rota[7]) prov=brreg+i;
    assert(prov && prov->init_ids[0][vaga]==campo[0]);
    *(uint32_t*)(reg_mendoza+0x308)=2u<<16;
    for (unsigned j=0;j<2;j++) rec_clubs(reg_mendoza)[j]=prov->init_ids[0][j]<<14;
    day_test=149;
    unsigned antes=inscricoes;
    assert(pe_local_direta(prov,2026) && inscricoes==antes);
    matches[primeira][0x1c]=0;
    if (rid_lote==63073) matches[primeira][0x1f]=9;
    assert(pe_local_direta(prov,2026) && inscricoes==antes+1 &&
           rec_clubs(reg_mendoza)[vaga]==campo[1]<<14 && prov->ids[0][1-vaga]==prov->init_ids[0][1-vaga]);
    matches[primeira][7]=0;
    assert(!pe_local_direta(prov,2026) && inscricoes==antes+1);
    matches[primeira][7]=0x40;
    printf("%s: %u jogos, uma vaga em Rodriguez de Mendoza, dois descensos e classificado alternativo.\n",
           rid_lote==63058?"San Nicolas":"Huambo",jogos);
    day_test=251;
    return;
  }
  if (rid_lote==63071) {
    assert(rota[7]==63042 && rota[8]==2 && segunda);
    assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==1 &&
           out[0]==campo[0] && out[2]==campo[2] && out[3]==campo[3]);
    brreg_t* prov=NULL;
    for (int i=0;i<brreg_count;i++) if (brreg[i].league==rota[7]) prov=brreg+i;
    assert(prov && prov->ngroups==1 && prov->init_ids[0][2]==campo[0]);
    uint32_t inscritos[5];memcpy(inscritos,prov->init_ids[0],sizeof inscritos);
    day_test=126;
    assert(pe_local_compor(2026,rota[7],inscritos,5)==1 && inscritos[2]==campo[0]);
    matches[segunda][0x1c]=2;
    matches[segunda][0x1f]=0;
    assert(pe_local_compor(2026,rota[7],inscritos,5)==1 && inscritos[2]==campo[1]);
    for (unsigned j=0;j<5;j++) if (j!=2) assert(inscritos[j]==prov->init_ids[0][j]);
    matches[segunda][7]=0;
    assert(pe_local_compor(2026,rota[7],inscritos,5)==-1);
    matches[segunda][7]=0x40;
    day_test=251;
    puts("Florida: seis jogos, dois descensos e uma vaga alternativa em Bongara, com as quatro outras vagas preservadas.");
    return;
  }
  if (rid_lote==63095) {
    assert(n==5 && jogos==10 && rota[7]==63055 && rota[8]==2);
    assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==1 && out[0]==campo[0]);
    uint32_t inscritos[6];
    memcpy(inscritos,campo_bagua,sizeof inscritos);
    assert(pe_local_compor(2026,63055,inscritos,6)==1 && inscritos[2]==campo[0]);
    for (unsigned j=1;j<=total;j++) {
      unsigned char* m=matches[j];
      uint32_t a=*(uint32_t*)(m+0x14)>>14,b=*(uint32_t*)(m+0x18)>>14;
      if (a==campo[0]) {m[0x1c]=0;m[0x1f]=2;}
      if (a==campo[1] && b==campo[2]) {m[0x1c]=0;m[0x1f]=2;}
    }
    assert(pe_local_compor(2026,63055,inscritos,6)==1 && inscritos[2]==campo[2]);
    for (unsigned j=0;j<6;j++) if (j!=2) assert(inscritos[j]==campo_bagua[j]);
#ifdef PE_BAGUA_POSICOES
    uint32_t times[6];
    for (unsigned i=0;i<6;i++) times[i]=inscritos[i]<<14;
    brreg_t* bagua=pe_group_config(63055,2026);
    const brgrid_t* grade_bagua=brreg_grid(63055,6);
    assert(bagua && grade_bagua);
    brgrid_t grade_base=*grade_bagua;
    brreg_t cfg_base=*bagua;
    for (unsigned recarga=0;recarga<2;recarga++) {
      *bagua=cfg_base;
      *(brgrid_t*)grade_bagua=grade_base;
      assert(pe_local_grade_bagua(times,2026) && bagua->ids[0][1]==campo[2] &&
             grade_bagua->ids[1]==campo[2] && grade_bagua->count==12);
    }
#endif
    matches[total][7]=0;
    assert(pe_local_compor(2026,63055,inscritos,6)==-1 && inscritos[2]==campo[2]);
    matches[total][7]=0x40;
    day_test=251;
    puts("La Peca: dez mandos, vaga de Bagua e troca isolada apos campanha alternativa.");
    return;
  }
#endif
  assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==2);
  assert(out[0]==campo[0] && out[1]==campo[1]);
  if (rota[1]==PE_DISTRITAL) {
    assert(out[2] && out[3] && out[2]!=out[3] && rota[7]==63019);
    uint32_t inscritos[16];memcpy(inscritos,campo_callao,sizeof inscritos);
    inscritos[rota[8]]=90001;inscritos[rota[8]+1]=90002;
    assert(pe_local_compor(2026,rota[7],inscritos,16)==1 &&
           inscritos[rota[8]]==campo[0] && inscritos[rota[8]+1]==campo[1]);
    unsigned jogos_lidos=total;total=0;
    assert(pe_local_compor(2026,rota[7],inscritos,16)==0);
    total=jogos_lidos;
    puts("La Perla: dez clubes, 45 jogos de referência, duas vagas para Callao e dois descensos apurados.");
    return;
  }
  assert(primeira && segunda);
  /* Reprocessa a campanha completa para fazer o vice ultrapassar o líder. */
  for (unsigned i=1;i<=total;i++) {
    unsigned a=*(uint32_t*)(matches[i]+0x14)>>14;
    unsigned b=*(uint32_t*)(matches[i]+0x18)>>14;
    if (a==campo[0] || b==campo[0] || a==campo[1] || b==campo[1]) {
      matches[i][0x1c]=a==campo[1]?4:b==campo[1]?0:b==campo[0]?3:0;
      matches[i][0x1f]=b==campo[1]?4:a==campo[1]?0:a==campo[0]?3:0;
    }
  }
  assert(fl26_swiss_peru_etapa_fechamento(2026,rid_lote,out,4)==2 && out[0]==campo[1]);
  puts("Tabela departamental: calendário incompleto bloqueado e duas campanhas apuradas no leitor instalado.");
}
#endif
#ifdef PE_GRUPOS_SEQUENCIAIS
static void chave_sequencia(const brreg_t* c,const uint32_t* dec,unsigned qtd)
{
  assert(c && c->nphases==1);
  const brreg_phase_t* fase=c->phases;
  uint8_t kind=brreg_phase_kind(c,0);
  unsigned char* round=round_test(c->cup,kind);
  assert(round && qtd==6u*fase->count*(1u+!!fase->second));
  *(uint16_t*)round=c->cup;round[0x204]=fase->count;
  br_row_t gr[BRREG_GROUPS][BRREG_GROUP_SIZE],ordem[BRREG_GROUP_SIZE];
  assert(brreg_tables(c,2026,gr,ordem));
  for (unsigned i=0;i<fase->count;i++) {
    uint32_t* slot=ko_slot(round,i);
    slot[0]=brreg_seed(fase->ref[i][!!fase->second],c,gr,ordem,NULL,NULL,NULL);
    slot[1]=brreg_seed(fase->ref[i][!fase->second],c,gr,ordem,NULL,NULL,NULL);
    slot[3]=i<<22;
    uint16_t* ids=(uint16_t*)(slot+2);
    ids[1]=0xffff;
    for (unsigned j=0;j<1u+!!fase->second;j++,dec+=6) {
      assert(dec[0]==slot[j]>>14 && dec[1]==slot[1-j]>>14);
      unsigned id=jogo(c->cup,kind,dec[2],slot[j],slot[1-j]);ids[j]=id;
      matches[id][0x1f]=dec[3];matches[id][0x1e]=dec[4];matches[id][0x21]=dec[5];
    }
  }
  assert(brreg_results(c,0,NULL,NULL));
}

static void grupos_sequenciais(void)
{
  uint32_t rota[11],vagas[2],out[4],campos[4][BRREG_GROUP_SIZE],placares[4][240],decisivos[4][72];
  uint32_t calendario[4*8];unsigned n_cal=0;
  unsigned rids[4],larguras[4],jogos[4],datas[4],ncopa[4],antes=inscricoes;
  for (unsigned i=0;i<11;i++) rota[i]=ler();
  for (unsigned i=0;i<2;i++) vagas[i]=ler();
  unsigned etapas=ler();assert(etapas==4 || etapas==2);
  total=0;
  assert(fl26_swiss_peru_etapa(rota,11)==11);
  for (unsigned f=0;f<etapas;f++) {
    uint32_t cfg[48],grade[4+3*60],passagem[8+BRREG_GROUP_SIZE];
    unsigned nc=ler(),ng=ler(),np=ler(),nk=ler();
    assert(nc<=48 && ng<=4+3*60 && np<=8+BRREG_GROUP_SIZE && nk<=72);
    ncopa[f]=nk;
    for (unsigned j=0;j<nc;j++) cfg[j]=ler();
    for (unsigned j=0;j<ng;j++) grade[j]=ler();
    unsigned n_datas=2+grade[2];
    assert(n_cal+n_datas<=sizeof calendario/sizeof *calendario);
    for (unsigned j=0;j<n_datas;j++) calendario[n_cal+j]=ler();
    rids[f]=grade[0];larguras[f]=grade[1]&255;jogos[f]=grade[3];datas[f]=calendario[n_cal+2];
    n_cal+=n_datas;
    assert(fl26_swiss_brregional(cfg,nc)==1 && fl26_swiss_brgrid(grade,ng)==(int)jogos[f]);
    unsigned char* rec=reg_test(rids[f]);
    *(uint32_t*)(rec+0x308)=larguras[f]<<16;
    for (unsigned j=0;j<larguras[f];j++) {
      campos[f][j]=ler();rec_clubs(rec)[j]=campos[f][j]<<14;
    }
    for (unsigned j=0;j<jogos[f]*4;j++) placares[f][j]=ler();
    for (unsigned j=0;j<np;j++) passagem[j]=ler();
    for (unsigned j=0;j<nk;j++) decisivos[f][j]=ler();
    if (f) {
      assert(np>=10 && !fl26_swiss_peru_grupos(passagem,np-1));
      unsigned ref=passagem[9];passagem[9]=passagem[8];
      assert(!fl26_swiss_peru_grupos(passagem,np));
      passagem[9]=ref;
      assert(fl26_swiss_peru_grupos(passagem,np)==(int)np);
    }
  }
  assert(fl26_swiss_br_dates(calendario,n_cal)==(int)etapas);
  pe_group_tick(2026,datas[0]);assert(inscricoes==antes+1);
  for (unsigned f=0;f<etapas;f++) {
    if (f+1<etapas) {
      pe_group_tick(2026,datas[f+1]);
      assert(inscricoes==antes+f+1);
    }
    for (unsigned j=0;j<jogos[f];j++) {
      unsigned* p=placares[f]+4*j;
      unsigned id=jogo(rids[f],0,p[2],p[0]<<14,p[1]<<14);matches[id][0x1f]=p[3];
    }
    if (ncopa[f]) {
      if (f+1<etapas) {
        assert(pe_local_prazo_preliminar(rids[f],2026)==datas[f+1]);
        pe_group_tick(2026,datas[f+1]);
        assert(inscricoes==antes+f+1);
      }
      chave_sequencia(pe_group_config(rids[f],2026),decisivos[f],ncopa[f]);
    }
    if (f+1<etapas) {
      pe_group_tick(2026,datas[f+1]);
      assert(inscricoes==antes+f+2);
      const uint32_t* inscritos=rec_clubs(reg_test(rids[f+1]));
      for (unsigned i=0;i<larguras[f+1];i++) assert(inscritos[i]==campos[f+1][i]<<14);
    }
  }
  assert(total==(etapas==4?72:85) && fl26_swiss_peru_etapa_fechamento(2026,rota[3],out,4)==2 &&
         out[0]==vagas[0] && out[1]==vagas[1]);
  uint32_t nacional[50];memcpy(nacional,cperu_ids,sizeof nacional);
  day_test=251;
  assert(pe_local_compor(2026,PE_LOCAL_NACIONAL,nacional,50)==1 &&
         nacional[rota[8]]==vagas[0] && nacional[pe_local_potes[rota[8]]-1]==vagas[1]);
  unsigned completos=total;total=jogos[0];
  assert(pe_local_compor(2026,PE_LOCAL_NACIONAL,nacional,50)==-1);
  total=0;
  assert(!pe_local_compor(2026,PE_LOCAL_NACIONAL,nacional,50));
  total=completos;
  if (etapas==2) {
    matches[total][0x1c]=3;
    assert(fl26_swiss_peru_etapa_fechamento(2026,rota[3],out,4)==2 &&
           out[0]==vagas[1] && out[1]==vagas[0]);
    puts("Puno: cinco grupos, seis series, dois triangulares, 85 jogos e dois desfechos da final.");
    return;
  }
  unsigned inicio=jogos[0]+1;
  for (unsigned i=inicio;i<=total;i++) *(uint16_t*)(matches[i]+4)=0;
  const pe_grupo_t* transicao=pe_group_entrada(rids[1],2026);
  uint32_t alternativo[BRREG_GROUP_SIZE];
  assert(pe_group_escolher(transicao,pe_group_config(rids[0],2026),alternativo));
  unsigned candidato=0;
  for (;candidato<larguras[0];candidato++) {
    unsigned i=0;
    while (i<larguras[1] && alternativo[i]>>14!=campos[0][candidato]) i++;
    if (i==larguras[1]) break;
  }
  assert(candidato<larguras[0]);
  brreg_t* config_destino=pe_group_config(rids[1],2026);
  brgrid_t* grade_destino=NULL;
  for (int i=0;i<brgrid_count;i++) if (brgrid[i].reg==rids[1]) grade_destino=brgrid+i;
  assert(grade_destino && config_destino);
  const brreg_t config_carregada=*config_destino;
  const brgrid_t grade_carregada=*grade_destino;
  uint32_t original=alternativo[0];alternativo[0]=campos[0][candidato]<<14;
  assert(pe_group_grade(transicao,alternativo,1));
  assert(rec_clubs(reg_test(rids[1]))[0]==alternativo[0]);
  br_row_t gr[BRREG_GROUPS][BRREG_GROUP_SIZE],ordem[BRREG_GROUP_SIZE];
  assert(brreg_tables(pe_group_config(rids[1],2026),2026,gr,ordem)==(int)larguras[1]);
  unsigned reaberturas=inscricoes;
  *config_destino=config_carregada;
  *grade_destino=grade_carregada;
  assert(pe_group_grade(transicao,alternativo,0) && inscricoes==reaberturas);
  assert(brreg_tables(config_destino,2026,gr,ordem)==(int)larguras[1] &&
         grade_destino->ids[0]==campos[0][candidato]);
  alternativo[0]=original;
  assert(pe_group_grade(transicao,alternativo,1));
  puts("Junin: 20, 16, oito e quatro clubes, 72 jogos, vaga alternativa e abertura nacional condicionada.");
}
#endif
#ifdef PE_LAMBAYEQUE_PONTOS
static unsigned lamb_pernas,lamb_calendario;

static char lamb_criar(void* ctx,void* vet,uint64_t r,uint64_t kind,uint64_t perna,uint64_t serie)
{
  assert(!ctx && r==PE_LAMB_CHAVE && perna<2 && !serie);
  uint32_t* campo=*(uint32_t**)vet;
  unsigned char* rodada=round_test((uint16_t)r,(uint8_t)kind);
  *(uint16_t*)rodada=(uint16_t)r;rodada[0x204]=1;
  uint32_t* slot=ko_slot(rodada,0);
  if (!perna) *(uint32_t*)(slot+2)=0xffffffffu;
  uint16_t* ids=(uint16_t*)(slot+2);
  ids[perna]=jogo((uint16_t)r,(uint8_t)kind,0,campo[perna],campo[1-perna]);
  matches[ids[perna]][7]=0;
  lamb_pernas|=1u<<perna;
  return 1;
}

static char lamb_agendar(void* ctx,uint64_t dia,uint64_t id)
{
  assert(ctx && id<=2 && dia==(id==1?150:157));
  lamb_calendario++;
  return 1;
}

static void lambayeque_acionamento(void)
{
  const unsigned kind=0x33;
  rid_chave=PE_LAMB_CHAVE;
  total=0;
  unsigned char* rodada=round_test(rid_chave,kind);
  memset(rodada,0,0x210);
  uint32_t campo[]={80001u<<14,80002u<<14};
  assert(br_make_kind_dates(rid_chave,kind,campo,2,150,157,NULL,"prova Lambayeque")==2);
  const uint16_t* ids=(const uint16_t*)(ko_slot(rodada,0)+2);
  assert(lamb_pernas==3 && lamb_calendario==2 && ids[0]!=ids[1] &&
         !(matches[ids[1]][7]&0x40));
  puts("Lambayeque, acionamento: agendador entrega ida e volta nativas; a prova offline termina antes da disputa.");
#ifdef PE_LAMBAYEQUE_MOTOR
  uint32_t* slot=ko_slot(rodada,0);slot[0]=campo[0];slot[1]=campo[1];
  unsigned char* ida=matches[ids[0]],*volta=matches[ids[1]];
  ida[7]=0x40;ida[0x1c]=1;ida[0x1f]=0;
  volta[7]=0x10;volta[0x1c]=2;volta[0x1f]=0;
  assert(pe_lamb_ida_no_registro(volta,2026)==ida);
  assert(pe_lamb_penaltis(ids[1])==1 && pe_lamb_prorrogacao(ids[1])==0);
  assert(pe_lamb_ia_decidida(NULL,volta)==0);
  volta[0x1c]=0;
  assert(pe_lamb_ia_decidida(NULL,volta)==1);
  for (unsigned k=0;k<4;k++) {
    const uint8_t outros[]={0x35,0x31,0x36,0};
    volta[6]=outros[k];
    assert(!pe_lamb_eh_volta(ids[1]));
  }
  volta[6]=kind;
  volta[7]=0x50;
  assert(!pe_lamb_eh_volta(ids[1]));
  volta[7]=0x10;
  ida[7]=0;
  assert(!pe_lamb_eh_volta(ids[1]));
  ida[7]=0x40;
  assert(!pe_lamb_ida_no_registro(volta,2027));
  pe_lamb_motor_ativo=0;
  assert(!pe_lamb_eh_volta(ids[1]) && brreg_defer_grid(PE_LAMB_LIGA));
  pe_lamb_motor_ativo=1;
  puts("Lambayeque: vinculo dos flags e da decisao da IA aos registros da volta, com controles de identidade e modo inativo.");
#endif
}

static void lambayeque(void)
{
  const uint32_t a=80001u<<14,b=80002u<<14;
  const uint8_t kind=0x33;
  brreg_t c={.league=PE_LAMB_LIGA,.cup=PE_LAMB_CHAVE,.year=2026};
  brreg_phase_t fase={.count=1,.second=1};
  rid_chave=c.cup;
  unsigned char* rodada=round_test(c.cup,kind);
  memset(rodada,0,0x210);
  *(uint16_t*)rodada=c.cup;rodada[0x204]=1;
  uint32_t* slot=ko_slot(rodada,0);slot[0]=a;slot[1]=b;
  uint16_t* ids=(uint16_t*)(slot+2);
  unsigned empatadas=0,agregado_desigual=0;
  for (unsigned i=0;i<14;i++) {
    unsigned g[7];
    for (unsigned k=0;k<7;k++) g[k]=ler();
    total=0;
    ids[0]=jogo(c.cup,kind,g[0],a,b);matches[ids[0]][0x1f]=g[1];
    ids[1]=jogo(c.cup,kind,g[2],b,a);matches[ids[1]][0x1f]=g[3];
    matches[ids[1]][0x1e]=matches[ids[1]][0x21]=0;
    uint32_t ganha=0,perde=0;
    if (g[4]!=g[5]) {
      empatadas++;
      agregado_desigual+=g[0]+g[3]!=g[1]+g[2];
      assert(!brreg_kind_results(&c,kind,&fase,NULL,NULL));
      matches[ids[1]][0x1e]=g[5];matches[ids[1]][0x21]=g[4];
      assert(brreg_kind_results(&c,kind,&fase,&ganha,&perde) && ganha==(g[6]?a:b));
    }
    matches[ids[1]][0x1e]=g[4];matches[ids[1]][0x21]=g[5];
    assert(brreg_kind_results(&c,kind,&fase,&ganha,&perde) &&
           ganha==(g[6]?b:a) && perde==(g[6]?a:b));
    matches[ids[1]][7]=0;
    assert(!brreg_kind_results(&c,kind,&fase,&ganha,&perde));
  }
  assert(empatadas==4 && agregado_desigual==2);
  puts("Lambayeque: gerenciador apurou 14 series, reteve quatro empates sem penaltis e inverteu as vagas com a cobranca.");
}
#endif
int main(void)
{
#if LPN_MAX > 256
  for (unsigned i=1;i<=262;i++) {
    char nome[32];snprintf(nome,sizeof nome,"Fase %u",i);
    assert(fl26_swiss_lphase_name(i,nome)==(int)i);
    assert(!strcmp(txtget_handler(NULL,lpn_text(i)),nome));
  }
  assert(!strcmp(txtget_handler(NULL,PPO_TEXT),"Playoff de acesso"));
#endif
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t entrada[6][11],campo[6][32],out[4];
  for (unsigned i=0;i<6;i++) for (unsigned j=0;j<11;j++) entrada[i][j]=ler();
  for (unsigned i=0;i<6;i++) {
    unsigned n=entrada[i][6];
    *(uint32_t*)(regs[i]+0x308)=n<<16;
    for (unsigned j=0;j<n;j++) {
      campo[i][j]=ler();
      rec_clubs(regs[i])[j]=campo[i][j]<<14;
    }
    brgrid[i]=(brgrid_t){.reg=rids[i],.clubs=n,.flags=BRGRID_REPLACE};
    memcpy(brgrid[i].ids,campo[i],n*sizeof campo[i][0]);
    assert(fl26_swiss_peru_etapa(entrada[i],11)==11);
  }
  brgrid_count=6;
  uint32_t invalida[11];memcpy(invalida,entrada[3],sizeof invalida);
  invalida[2]=PE_AYACUCHO;assert(!fl26_swiss_peru_etapa(invalida,11));
  memcpy(invalida,entrada[2],sizeof invalida);
  invalida[3]++;assert(!fl26_swiss_peru_etapa(invalida,11));
  assert(!pe_local_abrir_nacional(2026));
  day_test=251;
  assert(pe_local_abrir_nacional(2026) && pe_local_time(2026,48)==79148 &&
         !pe_local_reler(PE_LOCAL_NACIONAL,2026));
  day_test=119;pe_local_tick(2026,day_test);assert(inscricoes==0);
  turno(0);turno(1);
  assert(fl26_swiss_peru_etapa_fechamento(2026,63130,out,4)==1 &&
         out[0]==campo[0][0] && out[2]==campo[0][3] && out[3]==campo[0][4]);
  assert(fl26_swiss_peru_etapa_fechamento(2026,63131,out,4)==2 && out[0]==campo[1][0] && out[1]==campo[1][1]);
  pe_local_tick(2026,day_test);
  assert(inscricoes==1 && rec_clubs(regs[2])[0]>>14==campo[0][0]);
  turno(2);
  day_test=170;pe_local_tick(2026,day_test);
  assert(inscricoes==2 && rec_clubs(regs[4])[0]>>14==campo[0][0] && rec_clubs(regs[4])[1]>>14==campo[2][1]);
  day_test=180;pe_local_tick(2026,day_test);
  assert(inscricoes==3 && rec_clubs(regs[5])[0]>>14==campo[1][0] && rec_clubs(regs[5])[1]>>14==campo[1][1]);
  day_test=192;pe_local_tick(2026,day_test);
  assert(inscricoes==4 && rec_clubs(regs[3])[0]>>14==campo[3][0] && rec_clubs(regs[3])[1]>>14==campo[3][1]);
  turno(5);
  day_test=235;
  final(64039,53,79136,79127,0);
  assert(!pe_local_abrir_nacional(2026));
  final(64040,54,79148,79145,1);
  assert(pe_local_abrir_nacional(2026));
  assert(pe_local_time(2026,48)==79148 && pe_local_time(2026,45)==79145);
  assert(pe_local_time(2026,36)==79136 && pe_local_time(2026,27)==79127);
  assert(pe_local_time(2026,31)==campo[1][0] && pe_local_time(2026,26)==campo[1][1]);
  assert(pe_local_time(2026,1)==79101);
  final_t retidos[2]={*pe_local_reler(65475,2026),*pe_local_reler(65476,2026)};
  assert(state_final_age(65475)>=337-251 && state_final_age(65476)>=337-251);
  total=0;memset(g_final,0,sizeof g_final);g_nfinal=0;
  assert(!pe_local_abrir_nacional(2026));
  memcpy(g_final,retidos,sizeof retidos);g_nfinal=2;
  assert(pe_local_abrir_nacional(2026) && pe_local_time(2026,31)==campo[1][0]);
  assert(pe_local_abrir_nacional(2027) && pe_local_time(2027,0)==79100);
#ifdef PE_TACNA_CID
  tacna();
  puts("Tacna: seis partidas preliminares, melhor eliminado, seis jogos do quadrangular e final agendada uma vez.");
  ayacucho(campo[4]);
  pe_local_n=0;
  unsigned lotes=ler();
  for (unsigned i=0;i<lotes;i++) tabela_departamental();
#ifdef PE_GRUPOS_SEQUENCIAIS
  unsigned sequencias=ler();
  for (unsigned i=0;i<sequencias;i++) grupos_sequenciais();
#endif
#endif
  total=0;
  const uint32_t tumi=80001u<<14,zelada=80002u<<14;
  uint32_t quartas[4]={tumi,zelada,0,0},vencedor;
  uint16_t* jogos=(uint16_t*)(quartas+2);
  jogos[0]=jogo(64080,0,1,tumi,zelada);matches[jogos[0]][0x1f]=0;
  jogos[1]=jogo(64080,0,2,zelada,tumi);matches[jogos[1]][0x1f]=0;
  matches[jogos[1]][0x1e]=2;matches[jogos[1]][0x21]=4;
  assert(brreg_score_winner(quartas,&vencedor) && vencedor==zelada);
  puts("Lambayeque: o desempate padrao escolhe Zelada por 2-1 no agregado, mesmo lendo 2-4 nos penaltis.");
#ifdef PE_LAMBAYEQUE_PONTOS
  lambayeque_acionamento();
  lambayeque();
#endif
  free(block_test);
  puts("Peru: distrital de 5/6 clubes, dois descensos, provincial, salto de Callao de referência, finais distintas de Tacna e Ayacucho, tabela departamental, potes nacionais e releitura.");
  return 0;
}
