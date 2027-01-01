#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define CAL_MAXCLUBS 48
typedef void* HMODULE;
typedef struct {uint32_t *b,*e,*c;} vec32_t;
typedef unsigned char* (*clubrec_fn)(unsigned char*,uint64_t);
typedef void (*setclubs_fn)(uint64_t,vec32_t*,uint64_t);

static uintptr_t g_base=1;
static int anfa_moved, league_set_count, published, fail_publish, fail_a;
static uint32_t original[3][CAL_MAXCLUBS], current[3][CAL_MAXCLUBS], act[33], rights[17], segunda[3];
static uint32_t extra[2][16];
static _Alignas(8) unsigned char records[3][0x310];
static _Alignas(8) unsigned char teams[80][0x420];
static unsigned teams_n;
static const uint32_t regs[]={339,325,427};
static const unsigned before[]={14,14,28};
static const unsigned slots[]={201,187,289};
static void* fake_owner[10];
static void** owner_ptr=fake_owner;
static const unsigned char reader[]={0xe9,0xc0,0x70,0x0f,0x23,0x90,0x90,0x90,0x90,0x90,0x90,0x90,0x90};

#include "fl26_layout.h"
#define OWNER_RVA ((uintptr_t)&owner_ptr-g_base)
#define CLUBREC_RVA ((uintptr_t)team_record-g_base)
#define CLUB_SLOT_READER_RVA ((uintptr_t)reader-g_base)
#define SETCLUBS_RVA ((uintptr_t)setclubs-g_base)

static unsigned reg_pos(uint32_t r)
{
  for(unsigned i=0;i<3;i++) if(regs[i]==r) return i;
  assert(0);return 0;
}
static uint32_t* meta(unsigned i){return (uint32_t*)(records[i]+0x30c);}
static const unsigned char* find_record(uint16_t r){return records[reg_pos(r)];}
static int game_date(void){return 2027;}
static int calendar_closing_year(int d){return d;}
static int cal_exchanged(uint16_t r){return r==339;}
static int club_find(const uint32_t* values,int n,uint32_t h)
{
  for(int i=0;i<n;i++) if(values[i]>>14==h>>14) return i;
  return -1;
}
static int cal_list(uint16_t r,uint32_t* out)
{
  if(r==67 || r==338){
    memcpy(out,extra[r==338],sizeof extra[0]);return 16;
  }
  unsigned i=reg_pos(r),n=*meta(i)&0x7f;
  memcpy(out,current[i],n*sizeof *out);return (int)n;
}
static uint32_t club_handle(uint32_t h,int multiple){assert(multiple==1);return h;}
static unsigned char* team_record(unsigned char* block,uint64_t h)
{
  assert(block);
  for(unsigned i=0;i<teams_n;i++) if(*(uint32_t*)teams[i]==h) return teams[i];
  return NULL;
}
static void store_team(uint32_t h,unsigned slot)
{
  if(team_record((unsigned char*)teams,h)) return;
  assert(h && teams_n<80);
  *(uint32_t*)teams[teams_n]=h;
  fl26_assign_slot(teams[teams_n++],511,slot);
}
static void setclubs(uint64_t r,vec32_t* v,uint64_t flag)
{
  unsigned i=reg_pos((uint32_t)r),n=(unsigned)(v->e-v->b);
  assert(flag==1 && v->c-v->b==CAL_MAXCLUBS && (*meta(i)&0x7f)==n);
  league_set_count++;
  memset(current[i],0,sizeof current[i]);
  if(r==325 && fail_a) {fail_a=0;return;}
  memcpy(current[i],v->b,n*sizeof *v->b);
}
static int read_anfa(int y,uint32_t* v,int n)
{
  if(y!=2026 || n!=17) return 0;
  memcpy(v,rights,sizeof rights);return n;
}
static int read_segunda(int y,uint32_t* v,int n)
{
  if(y!=2026 || n!=3) return 0;
  memcpy(v,segunda,sizeof segunda);return n;
}
static int publish_b(int y,const uint32_t* v,int n)
{
  assert(y==2027 && n==28 && !memcmp(v,act+5,28*sizeof *v));
  published++;
  return fail_publish?0:n;
}
static HMODULE GetModuleHandleA(const char* name){return !strcmp(name,"fl26brasil.dll")?&owner_ptr:NULL;}
static void* GetProcAddress(HMODULE h,const char* symbol)
{
  assert(h==&owner_ptr);
  if(!strcmp(symbol,"fl26_swiss_anfa_movimentos")) return (void*)read_anfa;
  if(!strcmp(symbol,"fl26_swiss_ch3_fechamento")) return (void*)read_segunda;
  if(!strcmp(symbol,"fl26_swiss_anfa_inscritos")) return (void*)publish_b;
  return NULL;
}
#define logf(...) (void)0

#include "field_store_exato.h"
#include "chile_inscricoes_join.h"

static uint32_t ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned slot(uint32_t t)
{
  unsigned char* row=team_record((unsigned char*)teams,t<<14);
  assert(row);return fl26_club_slot(row,511);
}
static void restore(void)
{
  memcpy(current,original,sizeof current);
  for(unsigned i=0;i<3;i++) *meta(i)=0xf580|before[i];
}
int main(void)
{
  unsigned expected=ler();
  uint32_t a[16];
  for(unsigned n=0;n<3;n++) for(unsigned i=0;i<before[n];i++){
    original[n][i]=ler()<<14;store_team(original[n][i],slots[n]);
  }
  for(unsigned g=0;g<2;g++) for(unsigned i=0;i<16;i++) extra[g][i]=ler()<<14;
  for(unsigned i=0;i<3;i++) segunda[i]=ler();
  for(unsigned i=0;i<17;i++) rights[i]=ler();
  for(unsigned i=0;i<33;i++) act[i]=ler();
  for(unsigned i=0;i<expected;i++) a[i]=ler()<<14;
  for(unsigned i=5;i<33;i++) store_team(act[i]<<14,123);
  fake_owner[9]=&teams;
  restore();

  assert(fl26_join_anfa_admissoes(act,33)==1);
  uint32_t bad[33];memcpy(bad,act,sizeof bad);
  bad[5]=0;assert(!fl26_join_anfa_admissoes(bad,33));
  bad[5]=act[5];bad[1]=0;assert(!fl26_join_anfa_admissoes(bad,33));
  bad[1]=act[1];bad[5]=act[6];assert(!fl26_join_anfa_admissoes(bad,33));
  assert(!fl26_join_anfa_admissoes(act,32));

  memcpy(bad,act,sizeof bad);bad[3]=segunda[2];
  if(bad[4]==segunda[2]) bad[4]=0;
  assert(fl26_join_anfa_admissoes(bad,33)==1);
  anfa_exchange();
  assert(!anfa_moved && !league_set_count && !published && !memcmp(current,original,sizeof current));
  if(expected<16) {
    unsigned empty=act[3]?4:3;
    memcpy(bad,act,sizeof bad);bad[5]=segunda[empty-2];
    assert(fl26_join_anfa_admissoes(bad,33)==1);
    anfa_exchange();
    assert(!anfa_moved && !league_set_count && !published && !memcmp(current,original,sizeof current));
  }
  assert(fl26_join_anfa_admissoes(act,33)==1);
  uint32_t direto[3][CAL_MAXCLUBS];memcpy(direto,original,sizeof direto);
  assert(anfa_inscrever(act,segunda,rights,direto)==expected);
  fail_a=1;
  anfa_exchange();
  assert(!anfa_moved && league_set_count==4 && !published && !memcmp(current,original,sizeof current));
  for(unsigned i=0;i<3;i++) assert(*meta(i)==(0xf580|before[i]));
  fail_publish=1;
  anfa_exchange();
  assert(!anfa_moved && league_set_count==10 && published==1 && !memcmp(current,original,sizeof current));
  for(unsigned i=0;i<3;i++) assert(*meta(i)==(0xf580|before[i]));
  for(unsigned i=0;i<2;i++) assert(slot(segunda[i+1])==201);

  fail_publish=0;
  anfa_exchange();
  assert(anfa_moved && league_set_count==13 && published==2);
  assert((*meta(0)&0x7f)==14 && (*meta(1)&0x7f)==expected && (*meta(2)&0x7f)==28);
  for(unsigned i=0;i<2;i++){
    assert(club_find(current[0],14,rights[i]<<14)>=0 && slot(rights[i])==201);
    assert(club_find(current[0],14,segunda[i+1]<<14)<0);
    assert((club_find(current[1],expected,segunda[i+1]<<14)>=0)==!!act[3+i]);
    assert(club_find(current[2],28,segunda[i+1]<<14)<0);
    assert(slot(segunda[i+1])==(act[3+i]?187:123));
  }
  for(unsigned j=0;j<expected;j++) assert(club_find(current[1],expected,a[j])>=0 && slot(a[j]>>14)==187);
  for(unsigned j=0;j<28;j++) assert(current[2][j]>>14==act[5+j] && slot(act[5+j])==289);
  for(unsigned j=12;j<16;j++) assert(slot(rights[j])==123);
  anfa_exchange();assert(league_set_count==13 && published==2);
  printf("Segunda 14 / A %u / B 28; slots, rollback e reaplicacao verificados.\n",expected);
}

