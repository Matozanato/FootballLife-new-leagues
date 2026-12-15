#include "apf_intermedia_impar.h"

static uint32_t apf_interligas[20];

__declspec(dllexport) int fl26_join_apf_interligas(const uint32_t* v,int n)
{
  if (!v || n!=20 || v[0]<2028 || (v[0]&1) || v[2]>7 || !apf_interligas_id_clube(v[1])) return 0;
  for(unsigned i=1;i<20;i++) if(i!=2 && (!v[i] || v[i]>=0x40000u)) return 0;
  memcpy(apf_interligas,v,sizeof apf_interligas);
  return n;
}

static void apf_impar_exchange(void)
{
  if (apf_int_moved) return;
  int ano=calendar_closing_year(game_date());
  if(apf_interligas[0]!=(uint32_t)ano) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*ler_fn)(int,uint32_t*,int);
  typedef int (*guardar_fn)(int,const uint32_t*,int);
  ler_fn ler=layer?(ler_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_intermedia_impar"):NULL;
  guardar_fn guardar=layer?(guardar_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_ufi_inscrever"):NULL;
  uint32_t d[8];
  if (!ler || !guardar || ler(ano-1,d,7)!=7 || memcmp(d+4,apf_interligas+3,3*sizeof *d)) return;
  d[7]=apf_interligas[1];
  const uint16_t rids[]={342,343};
  uint32_t antes[2][CAL_MAXCLUBS],a[CAL_MAXCLUBS],b[CAL_MAXCLUBS],u[14],prox[14],ids[14],metas[2];
  int antigo[2];unsigned char* regs[2];
  for(unsigned i=0;i<2;i++) {
    antigo[i]=cal_list(rids[i],antes[i]);regs[i]=(unsigned char*)find_record(rids[i]);
    if(!regs[i] || (i==0?antigo[i]!=16:antigo[i]<16 || antigo[i]>21)) return;
    metas[i]=*(uint32_t*)(regs[i]+0x30c);
  }
  memcpy(a,antes[0],16*sizeof *a);memcpy(b,antes[1],(size_t)antigo[1]*sizeof *b);
  uint32_t v[CAL_MAXCLUBS];
  static const int largura[]={4,4,3,3};
  for(unsigned g=0,p=0;g<4;g++) {
    if(cal_list(62995+g,v)!=largura[g]) return;
    memcpy(u+p,v,(size_t)largura[g]*sizeof *u);p+=largura[g];
  }
  for(unsigned i=0;i<14;i++) {ids[i]=apf_interligas[6+i];prox[i]=ids[i]<<14;}
  int n=antigo[1];unsigned fora=apf_interligas[2];
  if (!apf_impar_trocar(a,b,&n,u,prox,d,fora,ano)) return;
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if (!blk || !mask) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  unsigned char *membros[6+14],*modelos[3];
  const uint32_t modelos_id[]={antes[0][0],antes[1][0],v[0]};
  for(unsigned i=0;i<3;i++) {
    modelos[i]=club(blk,modelos_id[i]);
    if(!modelos[i] || *(const uint32_t*)modelos[i]!=modelos_id[i]) return;
  }
  uint32_t *listas[]={a,b};int larguras[]={16,n};
  for(unsigned i=0;i<2;i++) for(int j=0;j<larguras[i];j++) {
    uint32_t id=listas[i][j]>>14,h=club_handle(id<<14,1);
    if(h>>14!=id) return;
    listas[i][j]=h;
  }
  uint32_t mov[]={d[0],d[3],d[7],d[4],d[5],d[6]};
  for(unsigned i=0;i<20;i++) {
    uint32_t id=i<6?mov[i]:ids[i-6],h=club_handle(id<<14,1);
    if(h>>14!=id || !(membros[i]=club(blk,h)) || *(const uint32_t*)membros[i]!=h) return;
  }
  for(unsigned i=0;i<2;i++) {
    field_store(rids[i],larguras[i],listas[i]);
    int j=0;
    if(cal_list(rids[i],v)==larguras[i]) while(j<larguras[i] && club_find(v,larguras[i],listas[i][j])>=0) j++;
    if(j==larguras[i] && (!i || guardar(ano,ids,14)==14)) continue;
    for(unsigned k=0;k<=i;k++) {
      field_store(rids[k],antigo[k],antes[k]);*(uint32_t*)(regs[k]+0x30c)=metas[k];
    }
    return;
  }
  uint32_t slots[3];for(unsigned i=0;i<3;i++) slots[i]=fl26_club_slot(modelos[i],mask);
  for(unsigned i=0;i<3;i++) fl26_assign_slot(membros[i],mask,slots[0]);
  for(unsigned i=0;i<3;i++) fl26_assign_slot(membros[3+i],mask,slots[(fora&(1u<<i))?2:1]);
  for(unsigned i=6;i<20;i++) fl26_assign_slot(membros[i],mask,slots[2]);
  apf_int_moved=1;
  logf("new year: Paraguay Intermedia %d -- %u/%u/%u promoted, Metro size %d",ano,d[0],d[3],d[7],n);
}
