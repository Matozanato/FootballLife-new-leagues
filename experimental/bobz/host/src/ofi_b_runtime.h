#include "ofi_b_edicao.h"

#define OFIB_PRE 53248u
#define OFIB_GR1 52224u
#define OFIB_GR2 54272u
static uint16_t ofib_registrando;

static int ofib_ativo(void)
{
  unsigned char* r=get_rec(OFIB_GR2);
  return r && *(const uint32_t*)(r+0x80)==827;
}

static int ofib_proprio(uint16_t rid)
{
  return (rid==OFIB_PRE || rid==OFIB_GR1 || rid==OFIB_GR2) && ofib_ativo();
}

static int ofib_resultado(int ano,uint8_t kind,unsigned duelos,int voltas,uint32_t* vence,uint32_t* perde)
{
  brreg_t c={.cup=OFIB_PRE,.year=ano};
  brreg_phase_t p={.count=duelos,.second=voltas};
  return brreg_kind_results(&c,kind,&p,vence,perde);
}

static void ofib_agendar(uint8_t kind,uint32_t* campo,unsigned n,int ano,int hoje,int ida,int volta,int limite)
{
  uint32_t flags[2];
  if (hoje<ida-3 || hoje>limite) return;
  br_new_edition(OFIB_PRE,&kind,1,ano,"Copa Nacional B");
  if (!br_round_legs(OFIB_PRE,kind,ano,n,flags) || br_all_legs(flags,n,volta!=0)) return;
  orc_list(OFIB_PRE,campo,2*n);
  brreg_schedule(OFIB_PRE,kind,campo,n,ano,hoje,ida,volta,limite,"Copa Nacional B");
}

static int ofib_merito(const void* a,const void* b)
{
  const br_row_t *x=a,*y=b;
  if(x->pts!=y->pts)return y->pts-x->pts;
  if(x->gd!=y->gd)return y->gd-x->gd;
  return y->gf-x->gf;
}

static uint32_t ofib_chave_sorteio(uint32_t clube,int ano)
{
  return ((clube>>14)*2654435761u) ^ ((uint32_t)ano*2246822519u);
}

static void ofib_ordenar(br_row_t* c,unsigned n,int ano)
{

  for(unsigned i=1;i<n;i++)for(unsigned j=i;j;j--){
    int cmp=ofib_merito(c+j,c+j-1);
    if(cmp>0 || (!cmp && ofib_chave_sorteio(c[j].club,ano)>ofib_chave_sorteio(c[j-1].club,ano)))break;
    br_row_t tmp=c[j];c[j]=c[j-1];c[j-1]=tmp;
  }
}

static int ofib_mata_ordem(uint32_t* clubes,unsigned n,uint8_t kind,int ano,br_row_t* out)
{
  uint16_t r=OFIB_PRE;
  for(unsigned i=0;i<n;i++)out[i]=(br_row_t){.club=clubes[i]};
  br_count(out,n,&r,1,ano,r,&kind,1,1);
  for(unsigned i=0;i<n;i++)if(out[i].played!=2)return 0;
  ofib_ordenar(out,n,ano);
  return 1;
}

static int ofib_selecao(int ano,const uint32_t* base,uint32_t* selecao)
{
  uint32_t fora[13];
  br_row_t perdedores[13];
  for(unsigned i=0;i<52;i++)selecao[i]=canon_club(base[i]<<14);
  if(!ofib_resultado(ano,48,13,1,selecao+52,fora) || !ofib_mata_ordem(fora,13,48,ano,perdedores))return 0;
  selecao[65]=perdedores[0].club;
  return 1;
}

static void ofib_cadastrar_grupo(uint16_t rid,const uint32_t* campo)
{
  ofib_registrando=rid;
  orc_list(rid,campo,20);
  br_rodadas_nova_edicao(rid,orc_cal_year(),"ofi_b_runtime");
  start_stage(0,rid);
  struct {uint16_t *b,*e,*c;} lista={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&lista);
  run_flush();
  ofib_registrando=0;
}

static int ofib_publicar_grupos(int ano,const uint32_t* selecao,int abrir)
{
  const uint16_t rids[]={OFIB_GR1,OFIB_GR2};
  for(unsigned h=0;h<2;h++){
    uint16_t r=rids[h];
    if(!get_rec(r))return 0;
    uint32_t grade[184]={r,20|BRGRID_RETURN,6,60},campo[20];
    for(unsigned i=0;i<60;i++){
      const uint8_t* j=ofib_grade[h][i];
      grade[4+3*i]=j[0];grade[5+3*i]=selecao[j[1]]>>14;grade[6+3*i]=selecao[j[2]]>>14;
    }
    for(unsigned i=0;i<20;i++)campo[i]=selecao[ofib_series[h*20+i]];
    if(fl26_swiss_brgrid(grade,184)!=60)return 0;
    if(abrir && !br_reg_matches(r,ano,NULL))ofib_cadastrar_grupo(r,campo);
  }
  return 1;
}

static int ofib_classificar(int ano,const uint32_t* selecao,br_row_t* primeiros,br_row_t* segundos)
{
  for(unsigned i=0;i<10;i++){
    br_row_t g[4]={0};
    uint16_t r=i<5?OFIB_GR1:OFIB_GR2;
    for(unsigned j=0;j<4;j++)g[j].club=selecao[ofib_series[i*4+j]];
    br_count(g,4,&r,1,ano,0,NULL,0,1);
    for(unsigned j=0;j<4;j++)if(g[j].played!=6)return 0;
    ofib_ordenar(g,4,ano);
    primeiros[i]=g[0];segundos[i]=g[1];
  }
  ofib_ordenar(segundos,10,ano);
  return 1;
}

static const int16_t* ofib_local(uint32_t c)
{
  unsigned id=c>>14;
  static const int16_t neutro[2]={0,0};
  return id>=150000 && id<150000+sizeof ofib_geo/sizeof *ofib_geo?ofib_geo[id-150000]:neutro;
}

static int ofib_distancia(uint32_t a,uint32_t b)
{
  const int16_t *x=ofib_local(a),*y=ofib_local(b);
  int lat=x[0]-y[0],lon=x[1]-y[1];
  return 4*lat*lat+3*lon*lon;
}

static void ofib_repechaje(br_row_t* candidatos,uint32_t* chaves)
{
  unsigned disponiveis=255;
  for(unsigned i=0;i<4;i++){
    unsigned a=0,b=8;
    while(!(disponiveis&(1u<<a)))a++;
    disponiveis^=1u<<a;
    for(unsigned j=0;j<8;j++)if((disponiveis&(1u<<j)) &&
      (b==8 || ofib_distancia(candidatos[a].club,candidatos[j].club)<
               ofib_distancia(candidatos[a].club,candidatos[b].club)))b=j;
    disponiveis^=1u<<b;
    chaves[i*2]=candidatos[a].club;
    chaves[i*2+1]=candidatos[b].club;
  }
}

static void ofib_oitavas(br_row_t* candidatos,int ano,uint32_t* campo)
{
  for(unsigned i=1;i<16;i++)for(unsigned j=i;j && ofib_local(candidatos[j].club)[1]<ofib_local(candidatos[j-1].club)[1];j--){
    br_row_t t=candidatos[j];candidatos[j]=candidatos[j-1];candidatos[j-1]=t;
  }
  for(unsigned i=0;i<2;i++){
    br_row_t* pote=candidatos+8*i;
    ofib_ordenar(pote,8,ano);
    for(unsigned j=0;j<4;j++){
      campo[8*i+2*j]=pote[7-j].club;
      campo[8*i+2*j+1]=pote[j].club;
    }
  }
}

__declspec(dllexport) int fl26_swiss_ofi_b_ascensoes(int ano,uint32_t* ids,int cap)
{
  uint32_t ganham[4];
  if(!ids || cap<4 || !ofib_ativo() || !ofib_resultado(ano,51,4,1,ganham,NULL))return 0;
  for(unsigned i=0;i<4;i++)ids[i]=ganham[i]>>14;
  return 4;
}

static int ofi_b_abertura(int ano,uint32_t b[52]);

static void ofib_campo_tela(int ano,int hoje)
{
  uint32_t b[52];
  if (ofi_b_abertura(ano,b)) campo_tela(827,ano,hoje,b,52);
}

static void ofib_tick(int ano,int hoje)
{
  if(ano>=2026 && ofib_ativo())ofib_campo_tela(ano,hoje);
  if(ano<2026 || hoje<103 || hoje>225 || !ofib_ativo())return;
  uint32_t selecao[66],campo[26],abertura[52];
  if (!ofi_b_abertura(ano,abertura)) return;
  for(unsigned i=0;i<26;i++)campo[i]=canon_club(abertura[i]<<14);
  ofib_agendar(48,campo,13,ano,hoje,106,113,117);
  if(hoje<118 || !ofib_selecao(ano,abertura,selecao) || !ofib_publicar_grupos(ano,selecao,hoje<=121))return;
  br_row_t primeiros[10],segundos[10],chaves[16];
  if(hoje<160 || !ofib_classificar(ano,selecao,primeiros,segundos))return;
  ofib_repechaje(segundos+2,campo);
  ofib_agendar(49,campo,4,ano,hoje,163,0,166);
  if(hoje<167 || !ofib_resultado(ano,49,4,0,campo,NULL))return;
  memcpy(chaves,primeiros,sizeof primeiros);memcpy(chaves+10,segundos,2*sizeof *segundos);
  for(unsigned i=0;i<4;i++){
    unsigned j=2;while(j<10 && !same_club(segundos[j].club,campo[i]))j++;
    if(j==10)return;
    chaves[12+i]=segundos[j];
  }
  ofib_oitavas(chaves,ano,campo);
  ofib_agendar(50,campo,8,ano,hoje,170,177,181);
  if(hoje<181 || !ofib_resultado(ano,50,8,1,campo,NULL) || !ofib_mata_ordem(campo,8,50,ano,chaves))return;
  for(unsigned i=0;i<4;i++){campo[2*i]=chaves[7-i].club;campo[2*i+1]=chaves[i].club;}
  ofib_agendar(51,campo,4,ano,hoje,184,191,195);
  if(hoje<195 || !ofib_resultado(ano,51,4,1,campo,NULL))return;
  uint32_t semi[]={campo[0],campo[3],campo[1],campo[2]};
  ofib_agendar(52,semi,2,ano,hoje,198,205,209);
  if(hoje<209 || !ofib_resultado(ano,52,2,1,campo,NULL) || !ofib_mata_ordem(campo,2,52,ano,chaves))return;
  campo[0]=chaves[1].club;campo[1]=chaves[0].club;
  ofib_agendar(54,campo,1,ano,hoje,212,219,225);
}
