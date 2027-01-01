/* Use the PR 168 offline clock to reproduce the PR 147 July playoff window. */
#define main upstream_entry
#include "test_access_lift.c"
#undef main

int main(void)
{
    lpre_t copa = {0};
    copa.poko = 1;
    copa.days[1] = 209;
#ifndef FL27_POKO_EDITION_TEST
    g_today_test = 209;
    g_lpre[0] = copa;
    /* Com o banco de teste ainda vazio, só o retorno por data evita chegar à leitura da chave. */
    poko_ko(0, NULL);
    printf("Antes: dia 209, a guarda original exige dia < 182.\n");
    return 1;
#else
    for (int ano = 2026; ano <= 2030; ano++) {
        g_year_now = ano;
        int grupo = -1;
        const int dias[] = {5, 146, 170, 182, 202, 208, 209, 243, 334};
        for (int i = 0; i < (int)(sizeof dias / sizeof dias[0]); i++) {
            g_today_test = dias[i];
            int edicao = poko_year(&copa);
            if (g_today_test == 170) grupo = edicao;
            if (g_today_test >= 182 && edicao != grupo) return 1;
            if ((poko_due(&copa, g_today_test) != 0) != (g_today_test >= 209)) return 1;
            if (g_today_test == 209) printf("%d: volta em julho, campeoes de grupo da edicao %d\n", ano, edicao);
        }
    }
    copa.days[1] = 153;  /* calendário brasileiro vigente */
    if (!poko_due(&copa, 153) || !poko_due(&copa, 181) || poko_due(&copa, 182)) return 1;
    copa.poko = 0;
    if (poko_due(&copa, 153)) return 1;
    puts("Cinco edicoes atravessam julho e dezembro. Calendario legado preservado.");
    return 0;
#endif
}
