#include "interior_mov.h"

#define TI_CID 845u
#define TI_GRUPO 63010u
#define TI_CHAVE 64130u
#define TI_ABERTURA 65494u
#define TI_FECHO 65496u
static uint32_t ti_edicao[65];
static uint16_t ti_registrando;

__declspec(dllexport) int fl26_swiss_interior_inscritos(const uint32_t* v,int n)
{
  if (!v || n!=65 || v[0]!=2027 || !ti_lista(v+1,64)) return 0;
  memcpy(ti_edicao,v,sizeof ti_edicao);
  return 64;
}

static int ti_ativo(void)
{
  unsigned char* r=get_rec(TI_CHAVE);
  if (!r || *(uint32_t*)(r+0x80)!=TI_CID) return 0;
  for(unsigned i=0;i<4;i++) {
    r=get_rec(TI_GRUPO+i);
    if (!r || *(uint32_t*)(r+0x80)!=TI_CID) return 0;
  }
  return 1;
}

static int ti_proprio(uint16_t rid)
{
  if (rid!=TI_CHAVE && (rid<TI_GRUPO || rid>=TI_GRUPO+4)) return 0;
  unsigned char* r=get_rec(rid);
  return r && *(uint32_t*)(r+0x80)==TI_CID;
}

static int ti_grade(uint16_t rid,const uint32_t* ids)
{
  uint32_t v[4+3*240]={rid,16|BRGRID_RETURN,30,240},anel[16];
  unsigned p=4;memcpy(anel,ids,sizeof anel);
  for(unsigned r=0;r<15;r++) {
    for(unsigned j=0;j<8;j++,p+=3) {
      uint32_t a=anel[j],b=anel[15-j];
      if ((r+j)&1) {uint32_t t=a;a=b;b=t;}
      v[p]=r+1;v[p+1]=a;v[p+2]=b;v[p+360]=r+16;v[p+361]=b;v[p+362]=a;
    }
    uint32_t ultimo=anel[15];memmove(anel+2,anel+1,14*sizeof *anel);anel[1]=ultimo;
  }
  return fl26_swiss_brgrid(v,4+3*240)==240;
}

static int ti_leitura(int ano,uint32_t* plano)
{
  for(unsigned i=0;i<2;i++) {
    uint32_t v[33];
    if(fl26_swiss_kept_table(TI_ABERTURA+i,390,v,33)!=33 || v[0]!=(uint32_t)ano) return 0;
    memcpy(plano+1+32*i,v+1,32*sizeof *v);
  }
  plano[0]=(uint32_t)ano;
  return ti_lista(plano+1,64);
}

static int ti_preparar(int ano,uint32_t* plano)
{
  if (ti_leitura(ano,plano)) return 1;
  if (ti_edicao[0]!=(uint32_t)ano || g_nfinal+2>FINAL_N) return 0;
  uint32_t reg[16],fed[6],campo[255];unsigned n=0;
  if (fl26_swiss_trfa_abertura(ano-1,reg,16)!=16 || fl26_swiss_federal_movimentos(ano-1,fed,6)!=6) return 0;
  for(unsigned g=0;g<8;g++) {
    unsigned char* r=get_rec(trfa_regs[g]);unsigned k=r?rec_count(r):0;
    if (k<2 || k>32 || n+k>255) return 0;
    for(unsigned j=0;j<k;j++)campo[n++]=rec_clubs(r)[j]>>14;
  }
  if (!ti_inscricao(ti_edicao,reg,fed,campo,n)) return 0;
  for(unsigned i=1;i<65;i++) if(br_registered_team(ti_edicao[i])>>14!=ti_edicao[i]) return 0;
  for(unsigned i=0;i<2;i++) {
    uint32_t v[33]={(uint32_t)ano};memcpy(v+1,ti_edicao+1+32*i,32*sizeof *v);
    chsc_reter(TI_ABERTURA+i,v,33);
  }
  return ti_leitura(ano,plano);
}

static void ti_listar(uint16_t rid,uint32_t* v)
{
  ti_registrando=rid;
  orc_list(rid,v,16);
  start_stage(0,rid);
  struct {uint16_t *b,*e,*c;} regs={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&regs);
  run_flush();
  ti_registrando=0;
}

static int ti_tabelas(int ano,const uint32_t* plano,uint32_t* ordem)
{
  for(unsigned g=0;g<4;g++) {
    uint16_t rid=TI_GRUPO+g;int jogadas=0;
    if(br_reg_matches(rid,ano,&jogadas)!=240 || jogadas!=240) return 0;
    br_row_t t[16];
    for(unsigned i=0;i<16;i++) t[i]=(br_row_t){.club=plano[1+16*g+i]<<14,.pos=(int)i};
    br_count(t,16,&rid,1,ano,0,NULL,0,1);br_sort(t,16);
    for(unsigned i=0;i<16;i++) {
      if (t[i].played!=30 || (i && !pc_compara(t+i-1,t+i))) return 0;
      ordem[16*g+i]=t[i].club>>14;
    }
  }
  return 1;
}

static const brreg_t ti_menu={.league=TI_GRUPO,.cup=TI_CHAVE,.ngroups=4,.group_sizes={16,16,16,16}};

static int ti_menu_tabelas(int ano)
{
  uint32_t plano[65];
  if (!ti_leitura(ano,plano)) return 0;
  for(unsigned g=0;g<4;g++) {
    uint16_t rid=TI_GRUPO+g;
    br_row_t tabela[16];
    for(unsigned i=0;i<16;i++) tabela[i]=(br_row_t){.club=plano[1+16*g+i]<<14,.pos=(int)i};
    br_count(tabela,16,&rid,1,ano,0,NULL,0,1);br_sort(tabela,16);
    for(unsigned i=0;i<16;i++) {
      br_row_t r=tabela[i];int d=r.pts-3*r.w;
      br_group_rows[g][i]=(br_screen_row){r.club,i+1,r.played,r.pts,r.w,d,r.played-r.w-d,r.gf,r.gf-r.gd,r.gd};
    }
    br_group_view[g][0]=(unsigned char*)br_group_rows[g];
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+16);
  }
  return 1;
}

static int ti_etapa(int ano,int dia,uint8_t kind,const uint32_t* sementes,unsigned n,
                    int ida,int volta,int vantagem,uint32_t* vencem,uint32_t* perdem)
{
  brreg_t c={.cup=TI_CHAVE,.year=ano};
  brreg_phase_t f={.count=n,.second=1,.flags=vantagem?BRREG_AGGREGATE:0};
  if (brreg_kind_results(&c,kind,&f,vencem,perdem)) return 1;
  uint32_t campo[16];ti_pares(sementes,n,campo);
  for(unsigned i=0;i<2*n;i++) campo[i]=canon_club(campo[i]<<14);
  uint16_t datas[8][2];
  for(unsigned i=0;i<n;i++){datas[i][0]=ida;datas[i][1]=volta;}
  chcup_agendar(TI_CHAVE,kind,ano,dia,campo,n,datas,ida,volta+4);
  return 0;
}

static void ti_semente(const uint32_t* s,uint32_t* v,unsigned n)
{
  for(unsigned i=0;i<n;i++)v[i]>>=14;
  for(unsigned i=1;i<n;i++) for(unsigned j=i;j && ti_pos(s,16,v[j])<ti_pos(s,16,v[j-1]);j--) {
    uint32_t t=v[j];v[j]=v[j-1];v[j-1]=t;
  }
}

static void ti_tick(int ano,int dia)
{
  if (ano!=2027 || dia<87 || !ti_ativo()) return;
  uint32_t plano[65];
  if (!ti_leitura(ano,plano) && (dia>96 || !ti_preparar(ano,plano))) return;
  if (dia<=96) for(unsigned g=0;g<4;g++) {
    uint16_t rid=TI_GRUPO+g;
    if(br_reg_matches(rid,ano,NULL)) continue;
    uint32_t h[16];
    for(unsigned i=0;i<16;i++) {
      uint32_t id=plano[1+16*g+i];h[i]=br_registered_team(id);
      if (h[i]>>14!=id) return;
    }
    if(ti_grade(rid,plano+1+16*g)) ti_listar(rid,h);
  }
  if (dia<275) return;
  uint32_t ordem[64],sementes[16],queda[16],oito[8],quatro[4],rep[4],res[2],acesso[6];
  if (!ti_tabelas(ano,plano,ordem) || !ti_cortes(plano,ordem,sementes,queda) ||
      !ti_etapa(ano,dia,51,sementes,8,276,283,1,oito,NULL)) return;
  ti_semente(sementes,oito,8);
  if (!ti_etapa(ano,dia,52,oito,4,290,297,1,quatro,rep)) return;
  ti_semente(sementes,quatro,4);ti_semente(sementes,rep,4);
  if (!ti_etapa(ano,dia,54,rep,2,304,311,0,res,NULL)) return;
  ti_semente(sementes,res,2);
  if (!ti_saida(quatro,res,queda,acesso)) return;
  uint32_t v[23]={(uint32_t)ano};
  memcpy(v+1,acesso,sizeof acesso);memcpy(v+7,queda,sizeof queda);
  chsc_reter(TI_FECHO,v,23);
}

__declspec(dllexport) int fl26_swiss_interior_movimentos(int ano,uint32_t* out,int n)
{
  uint32_t v[23];
  if (!out || n<22 || fl26_swiss_kept_table(TI_FECHO,120,v,23)!=23 || v[0]!=(uint32_t)ano) return 0;
  memcpy(out,v+1,22*sizeof *out);
  return 22;
}
