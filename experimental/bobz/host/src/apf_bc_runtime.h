#include "apf_bc_historico.h"
#include "apf_c_suspensao.h"

#define APF_B_METRO 343u
#define APF_B_HIST 65510u
#define APF_B_HIST_EXT 65497u
#define APF_BC_RET 65513u

static void apf_b_anterior(int ano,uint32_t t,unsigned* pontos,unsigned* jogos)
{
  const final_t* f=final_of(APF_B_HIST+ano%3u);
  if (f && f->n && f->club[0]==(uint32_t)ano) {
    for (unsigned i=1;i+1<f->n;i+=2) if (f->club[i]==t) {
      *pontos=f->club[i+1]>>8;*jogos=f->club[i+1]&255u;return;
    }
    if (f->n==39) {
      f=final_of(APF_B_HIST_EXT+ano%3u);
      if (f && f->n && f->club[0]==(uint32_t)ano)
        for(unsigned i=1;i+1<f->n;i+=2) if(f->club[i]==t) {
          *pontos=f->club[i+1]>>8;*jogos=f->club[i+1]&255u;return;
        }
    }
    return;
  }
  if (ano>=2024 && ano<=2026) {
    for (unsigned i=0;i<17;i++) if (apf_b_oficial[i][0]==t) {
      unsigned k=2u*(ano-2024)+1u;
      *pontos=apf_b_oficial[i][k];*jogos=apf_b_oficial[i][k+1u];return;
    }
  }
}

static int apf_b_descensos(int ano,uint32_t* out)
{
  unsigned char* b=get_rec(APF_B_METRO);
  if (!b) return 0;
  unsigned n=rec_count(b);
  if(n<16 || n>21) return 0;
  uint32_t base[21],campanha[43]={(uint32_t)ano};
  int jogados;
  if (br_reg_matches(APF_B_METRO,ano,&jogados)!=(int)(n*(n-1)) || jogados!=(int)(n*(n-1))) return 0;
  uint16_t rid=APF_B_METRO;
  br_row_t linhas[21];
  for(unsigned i=0;i<n;i++) {
    base[i]=rec_clubs(b)[i]>>14;
    if (!base[i] || brcup_has(base,i,base[i])) return 0;
    linhas[i]=(br_row_t){.club=rec_clubs(b)[i]};
  }
  br_count(linhas,n,&rid,1,ano,0,NULL,0,1);
  unsigned pts[21],j[21],ix[21];
  for(unsigned i=0;i<n;i++) {
    if(linhas[i].played!=(int)(2*(n-1)) || linhas[i].pts<0) return 0;
    pts[i]=linhas[i].pts;j[i]=linhas[i].played;
    campanha[2*i+1]=base[i];campanha[2*i+2]=(pts[i]<<8)|j[i];
    for (int y=ano-1;y>=ano-2;y--) {
      unsigned p=0,g=0;apf_b_anterior(y,base[i],&p,&g);
      if(!g) break;
      pts[i]+=p;j[i]+=g;
    }
    ix[i]=i;
    for (unsigned k=i;k && (pts[ix[k]]*j[ix[k-1]]<pts[ix[k-1]]*j[ix[k]] ||
         (pts[ix[k]]*j[ix[k-1]]==pts[ix[k-1]]*j[ix[k]] &&
          pe2_sorteio(base[ix[k]]<<14,ano)<pe2_sorteio(base[ix[k-1]]<<14,ano)));k--) {
      unsigned t=ix[k];ix[k]=ix[k-1];ix[k-1]=t;
    }
  }
  chsc_reter(APF_B_HIST+ano%3u,campanha,1+(n>19?19:n)*2);
  if (n>19) {
    uint32_t extra[5]={(uint32_t)ano};
    memcpy(extra+1,campanha+39,(n-19)*2*sizeof *extra);
    chsc_reter(APF_B_HIST_EXT+ano%3u,extra,1+(n-19)*2);
  }

  static int dito;
  if (pts[ix[1]]*j[ix[2]]==pts[ix[2]]*j[ix[1]] && dito!=ano) {
    dito=ano;
    logf("fl26swiss: APF Primera B %d -- empate exato de promedio no corte (%u e %u): sorteio, jogo extra nao modelado "
         "(G-43)",ano,base[ix[1]],base[ix[2]]);
  }
  out[0]=base[ix[0]];out[1]=base[ix[1]];return 2;
}

static int apf_bc_ativa(void)
{
  const unsigned char* c=get_rec(APF_C_REG);
  return c && *(const uint32_t*)(c+0x80)==831 && get_rec(APF_B_METRO);
}

static void apf_bc_tick(int ano,int dia)
{
  if (ano<2026 || dia<285 || !apf_bc_ativa()) return;
  uint32_t m[6]={0};
  if (fl26_swiss_kept_table(APF_BC_RET,70,m,6)==6 && m[4]==(uint32_t)ano && m[5]) return;
  m[4]=(uint32_t)ano;
  m[5]=apf_c_suspenso(ano);
  if (apf_b_descensos(ano,m+2)==2 && apf_c_classificar(ano,m,2)==2)
    chsc_reter(APF_BC_RET,m,6);
}

__declspec(dllexport) int fl26_swiss_apf_bc_fechamento(int ano,uint32_t* out,int cap)
{
  int atual=orc_cal_year();
  if (!out || cap<4 || (atual!=ano && atual!=ano+1) || !apf_bc_ativa()) return 0;
  uint32_t m[6];
  int n=fl26_swiss_kept_table(APF_BC_RET,70,m,6);
  if (n==6 && m[4]!=(uint32_t)ano) return 0;
  if (n<4) return 0;
  n=cap>=6 && n==6?6:4;
  memcpy(out,m,(unsigned)n*sizeof *out);
  return n;
}
