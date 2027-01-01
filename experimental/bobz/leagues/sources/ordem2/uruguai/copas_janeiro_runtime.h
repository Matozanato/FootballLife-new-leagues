#include "copas_janeiro_2026.h"

#define UR_SUPER 545u
#define UR_LIGACUP 64122u

static int ur_copas_ativas(void)
{
  const unsigned char* r=get_rec(UR_LIGACUP);
  return r && *(const uint32_t*)(r+0x80)==835;
}

static int ur_super_campo(int ano,uint32_t* campo)
{
  uint32_t dados[20];
  if (ano==2026) {dados[0]=1262;dados[2]=1263;}
  else if (fl26_swiss_ur1_fechamento(ano-1,dados,20)!=20) {
    if (ano!=2027) return 0;
    dados[0]=dados[2]=1263;dados[3]=73587;
  }
  unsigned liga=dados[0],inicial=dados[2];
  if (liga==inicial) inicial=dados[3];
  if (!liga || !inicial || liga==inicial) return 0;
  campo[0]=canon_club((ano==2026?inicial:liga)<<14);
  campo[1]=canon_club((ano==2026?liga:inicial)<<14);
  return 1;
}

static int ur_ligacup_duplicada(int ano,const uint32_t* final)
{
  uint32_t super[2];
  return ur_super_campo(ano,super) && has_club(super,2,final[0]) && has_club(super,2,final[1]);
}

static uint32_t ur_copa_jan_vencedor(uint16_t rid,int ano)
{
  uint32_t win,campos[4],final[2];
  if (rid==UR_SUPER) return chcup_edicao(UR_SUPER,54,ano,1,0,&win,NULL)?win:0;
  if (ano!=2026) return 0;
  if (chcup_edicao(UR_LIGACUP,54,ano,1,0,&win,NULL)) return win;
  if (!chcup_edicao(UR_LIGACUP,53,ano,2,0,campos,NULL)) return 0;
  for (unsigned i=0;i<2;i++) final[i]=campos[ur_ligacup_2026_ordem[12+i]];
  if (!ur_ligacup_duplicada(ano,final)) return 0;
  return chcup_edicao(UR_SUPER,54,ano,1,0,&win,NULL)?win:0;
}

static void ur_copas_tick(int ano,int hoje)
{
  if (!ur_copas_ativas() || ano<2026 || hoje<5 || hoje>40) return;
  uint32_t campo[16],s[2];
  int dia=ano==2026?31:23;
  uint16_t datas[][2]={{dia,0}};
  if (ur_super_campo(ano,s)) chcup_agendar(UR_SUPER,54,ano,hoje,s,1,datas,dia,dia+4);
  if (ano!=2026) return;
  for (unsigned i=0;i<16;i++) campo[i]=canon_club(ur_ligacup_2026_campo[i]<<14);
  static const unsigned livres[]={8,4,2,1};
  static const uint8_t fases[]={51,52,53,54};
  for (unsigned f=0,p=0,j=0;f<4;f++) {
    unsigned n=livres[f];uint32_t vence[8];
    const uint16_t (*dias)[2]=ur_ligacup_2026_datas+j;
    if (f==3 && ur_ligacup_duplicada(ano,campo)) return;
    chcup_agendar(UR_LIGACUP,fases[f],ano,hoje,campo,n,dias,dias[0][0],dias[n-1][0]+4);
    if (f==3 || !chcup_edicao(UR_LIGACUP,fases[f],ano,n,0,vence,NULL)) return;
    for (unsigned i=0;i<n;i++) campo[i]=vence[ur_ligacup_2026_ordem[p++]];
    j+=n;
  }
}
