/* Transporte em memória para o mesmo cal_exchange distribuído na candidata. */
#include <stdint.h>
#include <assert.h>
#include <string.h>
extern int fl26_swiss_ec_table(uint16_t,int,uint32_t*,uint8_t*,int);
static unsigned char* ec_prova_clube(unsigned char*,uint64_t);
static int ec_prova_tabela(uint16_t,uint32_t*,uint8_t*);
static int ec_prova_lista(uint16_t,uint32_t*);
static void ec_prova_gravar(uint16_t,uint32_t*,int);
#define DllMain ec_test_DllMain
#include "fl26join.c"

static uint32_t inscritos[2][16];
static unsigned char equipes[28][0x64c];
static uint32_t handles[28];
static unsigned gravados;
static int ec_prova_tabela(uint16_t id,uint32_t* c,uint8_t* p){assert(!"leitura prematura da tabela ordinária");return 0;}
static unsigned char* ec_prova_clube(unsigned char* blk,uint64_t h){
    (void)blk;
    for(unsigned i=0;i<28;i++)if(handles[i]==h)return equipes[i];
    assert(!"clube fora dos 28 presentes");return NULL;
}
static int ec_prova_lista(uint16_t id,uint32_t* out){
    int b=id==341,n=b?12:16;assert(b||id==224);memcpy(out,inscritos[b],n*sizeof *out);return n;
}
static void ec_prova_gravar(uint16_t id,uint32_t* vetor,int n){
    assert(n==(id==224?16:12)); memcpy(inscritos[id==341],vetor,n*sizeof *vetor);gravados++;
}
void ec_reabrir(const uint32_t* a,const uint32_t* b){
    memcpy(inscritos[0],a,16*sizeof *a);memcpy(inscritos[1],b,12*sizeof *b);
    memcpy(handles,a,16*sizeof *a);memcpy(handles+16,b,12*sizeof *b);
    g_ncpair=1;g_cpair[0]=(cpair_t){224,341,2};g_cpair_done[0]=0;gravados=0;
}
void ec_fechar(unsigned primeiro,unsigned segundo){
    const uint16_t regs[]={224,341};
    cal_exchange(regs,2);
    if(!primeiro){assert(!gravados && !g_cpair_done[0]);return;}
    assert(gravados==2 && g_cpair_done[0]);
    unsigned a=0,b=0,filial=0;
    for(int i=0;i<16;i++){
        unsigned id=inscritos[0][i]>>14;
        a+=(id==primeiro);b+=(id==segundo);filial+=id==73497||id==73499;
        for(int j=i+1;j<16;j++)assert(inscritos[0][j]!=inscritos[0][i]);
        for(int j=0;j<12;j++)assert(inscritos[0][i]!=inscritos[1][j]);
    }
    assert(a==1 && b==1 && !filial);
    cal_exchange(regs,2);assert(gravados==2);
}
