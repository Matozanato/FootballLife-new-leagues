/* Reinscrição de 2026 e duas aberturas alternativas da vaga indireta de 2027. */
#include "fl26chain.c"
#include <assert.h>
#include <stdlib.h>

static uint32_t inscricao[16];

static char guardar(uint64_t id, vec32_t* lista, uint64_t flag)
{
    assert(id == 538 && vcount32(lista) == 16);
    memcpy(inscricao, lista->b, sizeof inscricao);
    return 1;
}

int main(void)
{
    unsigned char* imagem = calloc(1, OWNER_RVA + 0x100);
    unsigned char* dono = calloc(1, 0x100);
    unsigned char* bloco = calloc(1, REG_ARRAY_OFF + (size_t)REG_CAP * REG_STRIDE);
    assert(imagem && dono && bloco);
    *(unsigned char**)(imagem + OWNER_RVA) = dono;
    *(unsigned char**)(dono + 0x48) = bloco;
    g_base = (uintptr_t)imagem;
    g_tramp_set = (unsigned char*)(uintptr_t)guardar;
    unsigned char* primeiro = bloco + REG_ARRAY_OFF;
    for (int i=0; i<REG_CAP; i++) *(uint16_t*)(primeiro + i * REG_STRIDE) = 0xffff;
    *(uint16_t*)primeiro = 223;
    uint32_t* elite = (uint32_t*)(primeiro + 0x170);
    const unsigned ids[] = {73385,73387,73386,2283,73388,73390,73389,73391,
                            73392,73393,73394,73395,73396,73397,2502,73398};
    for (int i=0; i<16; i++) elite[i] = ids[i] << 14;
    elite[16] = UINT32_MAX;
    uint16_t copa[] = {538|CUP_ALL,223,0}, tamanho[] = {538,16};
    assert(fl26_chain_cups(copa,1) == 1 && fl26_chain_cupsize(tamanho,1) == 1);
    uint32_t anterior[32] = {0};
    for (int cenario=0; cenario<3; cenario++) {
        if (cenario == 1) elite[0] = 75088u << 14;
        if (cenario == 2) elite[1] = 75092u << 14;
        assert(cup_fix(&g_cup[0],anterior,cenario ? 16 : 32,0,"temporada"));
        assert(!memcmp(inscricao,elite,sizeof inscricao));
        memcpy(anterior,inscricao,sizeof inscricao);
        assert(!cup_fix(&g_cup[0],anterior,16,0,"releitura"));
    }
    free(imagem);free(dono);free(bloco);
    puts("Copa 538 reinscrita com os 16 da elite nas aberturas com um e dois promovidos.");
    return 0;
}
