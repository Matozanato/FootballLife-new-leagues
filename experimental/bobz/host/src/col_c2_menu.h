#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#define COL_C2_CID 703u
#define COL_C2_GROUPS 27u
#define COL_C2_LARGURA 12u

typedef struct { uint16_t rid; uint8_t quantidade; uint32_t ids[COL_C2_LARGURA]; } col_c2_grupo;
#include "col_c2_dados.h"
static const brreg_t col_c2_menu={.league=960,.ngroups=COL_C2_GROUPS};

static int col_c2_ativo(uint32_t cid)
{
  if (cid!=COL_C2_CID || orc_cal_year()<2027) return 0;
  for (unsigned i=0;i<8;i++) {
    unsigned char* r=get_rec(col_c2_blocos[i][0]);
    if (!r || *(const uint32_t*)(r+0x80)!=cid ||
        rec_count(r)!=col_c2_blocos[i][1]) return 0;
  }
  return 1;
}

static int col_c2_ordem(const br_row_t* a,const br_row_t* b);
static int col_c2_q(const void* a,const void* b){return col_c2_ordem(a,b);}
static int col_c2_ordem(const br_row_t* a,const br_row_t* b)
{
  if (a->pts!=b->pts) return a->pts-b->pts;
  if (a->w!=b->w) return a->w-b->w;
  if (a->gd!=b->gd) return a->gd-b->gd;
  int ga=a->gf-a->gd,gb=b->gf-b->gd;
  int ia=!ga && a->gf,ib=!gb && b->gf;
  if (ia!=ib) return !!ia-!!ib;
  if (!ia && !ib) {
    int dividido=a->gf*(gb?gb:1)-b->gf*(ga?ga:1);
    if (dividido) return dividido;
  }
  if (a->gf!=b->gf) return a->gf-b->gf;
  return gb-ga;
}

static int col_c2_tabelas(int ano)
{
  uint32_t total;
  const unsigned char* jogos=br_matches(&total);
  for (unsigned g=0;g<COL_C2_GROUPS;g++) {
    const col_c2_grupo* grupo=col_c2_grupos+g;
    unsigned n=grupo->quantidade;
    unsigned char* rec=get_rec(grupo->rid);
    if (!rec || n<2 || n>COL_C2_LARGURA) return 0;
    uint32_t* inscritos=rec_clubs(rec);
    unsigned largura=rec_count(rec);
    br_row_t t[COL_C2_LARGURA]={{0}};
    unsigned mandos[COL_C2_LARGURA]={0};
    const brgrid_t* grade=NULL;
    unsigned slots[BRGRID_CLUBS];
    for (int i=0;i<brgrid_count;i++)
      if (brgrid[i].reg==grupo->rid && brgrid[i].clubs==largura) { grade=brgrid+i; break; }
    if (grade && !brgrid_slots(grade,inscritos,slots)) return 0;
    for (unsigned i=0;i<n;i++) {
      unsigned j=0;
      if (grade) {
        while (j<largura && grade->ids[j]!=grupo->ids[i]) j++;
      } else {
        while (j<largura && inscritos[j]>>14!=grupo->ids[i]) j++;
      }
      if (j==largura) return 0;
      t[i].club=inscritos[grade?slots[j]:j];
    }
    for (unsigned i=0;jogos && i<total;i++) {
      const unsigned char* m=jogos+(size_t)i*MATCH_STRIDE;
      if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=grupo->rid ||
          *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO || !(m[7]&0x40)) continue;
      unsigned h=0,a=0;
      while (h<n && !same_club(t[h].club,*(const uint32_t*)(m+0x14))) h++;
      while (a<n && !same_club(t[a].club,*(const uint32_t*)(m+0x18))) a++;
      if (h==n && a==n) continue;
      if (h==n || a==n || h==a || (mandos[h]&(1u<<a))) return 0;
      mandos[h]|=1u<<a;
      int x=m[0x1c],y=m[0x1f];
      t[h].played++;t[a].played++;
      t[h].w+=x>y;t[a].w+=y>x;
      t[h].pts+=3*(x>y)+(x==y);t[a].pts+=3*(y>x)+(x==y);
      t[h].gf+=x;t[a].gf+=y;
      t[h].gd+=x-y;t[a].gd+=y-x;
    }
    for (unsigned i=1;i<n;i++) for (unsigned j=i;j && col_c2_ordem(t+j,t+j-1)>0;j--) {
      br_row_t a=t[j];t[j]=t[j-1];t[j-1]=a;
    }
    desempate_sorteio(t,n,sizeof *t,col_c2_q,ano);
    for (unsigned i=0;i<n;i++) {
      br_row_t r=t[i];int d=r.pts-3*r.w;
      br_group_rows[g][i]=(br_screen_row){r.club,i+1,r.played,r.pts,r.w,d,r.played-r.w-d,r.gf,r.gf-r.gd,r.gd};
    }
    br_group_view[g][0]=(unsigned char*)br_group_rows[g];
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+n);
  }
  return 1;
}

static int col_c2_classificados(int ano,uint32_t classificados[3][40],unsigned n[3])
{
  if (!col_c2_ativo(COL_C2_CID) || orc_cal_year()!=ano || !col_c2_tabelas(ano)) return 0;
  n[0]=n[1]=n[2]=0;
  for (unsigned g=0;g<COL_C2_GROUPS;g++) {
    unsigned campo=col_c2_grupos[g].quantidade;
    unsigned vagas=campo<=6?2:campo<=8?3:campo<=10?4:5;
    unsigned zona=g<16?0:g<24?1:2;
    const br_screen_row* t=br_group_rows[g];
    if (campo<=vagas || n[zona]+vagas>40) return 0;
    for (unsigned i=0;i<campo;i++) if ((unsigned)t[i].played!=2*(campo-1)) return 0;
    for (unsigned i=0;i<vagas;i++) classificados[zona][n[zona]++]=t[i].club;
  }
  return 1;
}
