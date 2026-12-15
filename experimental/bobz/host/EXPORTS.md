# Host export reference

[Build the offline host](README.md) · [Integration guide](../native/HOST.md)

These declarations were matched by name to the 194 exports of the reference build. Use this list to find definitions. Many functions require game-owned state. Only the calls exercised by the offline tests have been checked here. Installation is disabled. A matching name does not prove calling convention or behavioral compatibility.

| Source | C declaration |
|---|---|
| [fl26swiss.c](src/fl26swiss.c) | `void fl26_brasil_afc_close(const uint16_t* closing, int count)` |
| [diretoria_judges.h](src/diretoria_judges.h) | `uint32_t fl26_brasil_dj_pick(const unsigned char* regs, uint32_t n, uint32_t stride, uint32_t club, uint32_t first, const uint32_t* pares, int npares)` |
| [diretoria_judges.h](src/diretoria_judges.h) | `int fl26_brasil_dj_stub(unsigned char* t, uint64_t at, uint64_t yes, uint64_t no)` |
| [sorteio_instancia1.h](src/sorteio_instancia1.h) | `int fl26_brasil_i1_sorteio_portao(void)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_brasil_install_layer(uint64_t base)` |
| [brasil_selecao.h](src/brasil_selecao.h) | `int fl26_brasil_pick_cid(unsigned slot, unsigned cid)` |
| [brasil_selecao.h](src/brasil_selecao.h) | `void fl26_brasil_pick_flags(void)` |
| [brasil_selecao.h](src/brasil_selecao.h) | `int fl26_brasil_pick_keep(unsigned slot, const char* name, const uint32_t* ids, unsigned n)` |
| [brasil_selecao.h](src/brasil_selecao.h) | `int fl26_brasil_pick_place(unsigned slot, unsigned after, unsigned flag)` |
| [brasil_selecao.h](src/brasil_selecao.h) | `int fl26_brasil_pick_split(unsigned slot, const char* name, const uint32_t* ids, unsigned n)` |
| [brasil_selecao.h](src/brasil_selecao.h) | `int fl26_brasil_pick_src(unsigned slot, const uint16_t* src, unsigned nsrc, const uint16_t* excl, unsigned nexcl)` |
| [brasil_selecao.h](src/brasil_selecao.h) | `int fl26_brasil_pick_state(unsigned slot, const char* name, const uint32_t* ids, unsigned n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_access(const uint16_t* v, int n)` |
| [chile_inscricoes_swiss.h](src/chile_inscricoes_swiss.h) | `int fl26_swiss_anfa_inscritos(int ano,const uint32_t* ids,int n)` |
| [chile_anfa_runtime.h](src/chile_anfa_runtime.h) | `int fl26_swiss_anfa_movimentos(int ano,uint32_t* out,int cap)` |
| [apf_bc_runtime.h](src/apf_bc_runtime.h) | `int fl26_swiss_apf_bc_fechamento(int ano,uint32_t* out,int cap)` |
| [apf_primera_c.h](src/apf_primera_c.h) | `int fl26_swiss_apf_c_acessos(int ano,uint32_t* ids,int n)` |
| [apf_c_suspensao.h](src/apf_c_suspensao.h) | `int fl26_swiss_apf_c_suspenso_de(int ano,uint32_t* out,int cap)` |
| [apf_copa_atos.h](src/apf_copa_atos.h) | `int fl26_swiss_apf_copa_wo(const uint32_t* v,int n)` |
| [apf_intermedia_runtime.h](src/apf_intermedia_runtime.h) | `int fl26_swiss_apf_intermedia_fechamento(int ano,uint32_t* out,int cap)` |
| [apf_intermedia_runtime.h](src/apf_intermedia_runtime.h) | `int fl26_swiss_apf_intermedia_impar(int ano,uint32_t* out,int cap)` |
| [apf_nacional_b_runtime.h](src/apf_nacional_b_runtime.h) | `int fl26_swiss_apf_nacional_b_acesso(int ano,uint32_t* out,int cap)` |
| [apf_profissionais_runtime.h](src/apf_profissionais_runtime.h) | `int fl26_swiss_apf_prof_fechamento(int ano,uint32_t* out,int cap)` |
| [apf_intermedia_runtime.h](src/apf_intermedia_runtime.h) | `int fl26_swiss_apf_ufi_inscrever(int ano,const uint32_t* campo,int cap)` |
| [virada_swiss.h](src/virada_swiss.h) | `int fl26_swiss_argentina_fechamento(int ano,ar_fecho* f,int cap)` |
| [ascenso_ec_runtime.h](src/ascenso_ec_runtime.h) | `int fl26_swiss_ascenso_ec_fechamento(int ano,uint32_t* out,int cap)` |
| [ascenso_ec_runtime.h](src/ascenso_ec_runtime.h) | `int fl26_swiss_ascenso_ec_pichincha(const uint32_t* v,int n)` |
| [copa_auf_runtime.h](src/copa_auf_runtime.h) | `int fl26_swiss_aucup_fechamento(int ano,uint32_t* times,int cap)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_auf_c_acessos(uint32_t year, uint32_t* out, int capacity)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_auf_d_acesso(uint32_t year,uint32_t* id)` |
| [medias_b.h](src/medias_b.h) | `int fl26_swiss_auf_table(uint16_t reg,int year,uint32_t* clubs,uint8_t* played,int capacity)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_aug_supercups(const uint16_t* v, int n)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_b_access_calendar(const uint32_t* v, int n)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_b_access_cups(const uint32_t* v, int n)` |
| [copa_colombia_runtime.h](src/copa_colombia_runtime.h) | `int fl26_swiss_betcup_fechamento(int ano,uint32_t* out,int cap)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_br_b_winners(uint32_t year, uint32_t* out, int cap)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_br_calendar_ids(uint8_t* ids, int capacity)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_br_closed_order(uint32_t reg, uint32_t year, const uint32_t* clubs, int n, int games, uint32_t* order)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_br_continental(const uint32_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_br_dates(const uint32_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_br_fixture_days(const uint32_t* v, int n)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_br_mineiro(const uint32_t* v, int n)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_br_phase_2026(const uint32_t* values, int count)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_brcatalog(const uint32_t* rows, int count)` |
| [brasil_copa.h](src/brasil_copa.h) | `int fl26_swiss_brcup(const uint32_t* v, int n)` |
| [brasil_copa.h](src/brasil_copa.h) | `int fl26_swiss_brcup_blocks_legacy(uint32_t reg, uint32_t year)` |
| [brcup_campo.h](src/brcup_campo.h) | `int fl26_swiss_brcup_campo(const uint32_t* v, int n)` |
| [brasil_copa.h](src/brasil_copa.h) | `int fl26_swiss_brcup_draw(const uint32_t* in, int n)` |
| [brasil_copa.h](src/brasil_copa.h) | `int fl26_swiss_brcup_edition(uint32_t year, const uint32_t* input, int n, const uint32_t* ranks, unsigned rank_count)` |
| [brasil_copa.h](src/brasil_copa.h) | `int fl26_swiss_brcup_finalists(uint32_t reg, uint32_t kind, uint32_t seed, uint32_t year, uint32_t* out)` |
| [brasil_copa.h](src/brasil_copa.h) | `int fl26_swiss_brcup_qualify(const uint32_t* in, int n, uint32_t* out, int cap)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brcup_regional_substitute(uint32_t reg, uint32_t kind, uint32_t seed, uint32_t year, const uint32_t* taken, unsigned count, uint32_t* chosen)` |
| [brasil_copa.h](src/brasil_copa.h) | `int fl26_swiss_brcup_rnc(const uint32_t* in, int n)` |
| [brasil_copa.h](src/brasil_copa.h) | `int fl26_swiss_brcup_route(const uint32_t* in, int n)` |
| [brasil_copa.h](src/brasil_copa.h) | `int fl26_swiss_brcup_seed(const uint32_t* v, int n)` |
| [brasil_copa.h](src/brasil_copa.h) | `int fl26_swiss_brcup_takeover(const uint32_t* in, int n)` |
| [brasil_grid.h](src/brasil_grid.h) | `int fl26_swiss_brgrid(const uint32_t* v, int n)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brregional(const uint32_t* v, int n)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brregional_blocks_legacy(uint32_t reg, uint32_t year)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brregional_reserve(const uint32_t* v, int n)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brregional_states(uint32_t year, const uint32_t* in, int n)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_brstate_closed_table(uint32_t reg, uint32_t year, const uint32_t* listed, int n, int games, uint32_t* ordered)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brstate_forro(const uint32_t* v, int n)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brstate_group_last(uint32_t league, uint32_t year, uint32_t* out, int cap)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brstate_losses(uint32_t cup, uint32_t year, uint32_t* out, int cap)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brstate_order(uint32_t league, uint32_t year, uint32_t* out, int cap)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brstate_pool(const uint32_t* v, int n)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_brstate_pool_order(uint32_t reg, uint32_t year, uint32_t* out, int cap)` |
| [brasil_engine.h](src/brasil_engine.h) | `void fl26_swiss_brstate_sort_live(uint32_t reg, unsigned char* table, const uint32_t* listed, int count)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_brstate_wins_first(const uint32_t* regs, int count)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_calendar_supercups(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_calendar_year(const uint16_t* ids, int n)` |
| [caliente_runtime.h](src/caliente_runtime.h) | `int fl26_swiss_caliente_premios(int ano,uint32_t* out,int n)` |
| [campo_blocos.h](src/campo_blocos.h) | `int fl26_swiss_campo_bloco(const uint32_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_ccup(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_ccup_alt(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_ccup_cal(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_ccup_first(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_ccup_like(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_ccup_opts(const uint32_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_ccup_zone(const uint16_t* v, int n)` |
| [supercopa_chile_runtime.h](src/supercopa_chile_runtime.h) | `int fl26_swiss_ch1_fechamento(int ano,uint32_t* out,int cap)` |
| [chile_segunda_runtime.h](src/chile_segunda_runtime.h) | `int fl26_swiss_ch3_fechamento(int ano,uint32_t* out,int cap)` |
| [ascenso_chile.h](src/ascenso_chile.h) | `int fl26_swiss_ch_ascenso_order(unsigned year,uint32_t* ranks,int cap)` |
| [brasil_regional.h](src/brasil_regional.h) | `uint32_t fl26_swiss_ch_liguilla_winner(unsigned year)` |
| [copa_chile_nacional_runtime.h](src/copa_chile_nacional_runtime.h) | `int fl26_swiss_chcup_fechamento(int ano,uint32_t* out,int cap)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_club_pool(void)` |
| [carga.h](src/carga.h) | `int fl26_swiss_co_desempate(const uint32_t* v,int n)` |
| [col_c2_fases.h](src/col_c2_fases.h) | `int fl26_swiss_col_amador_fechamento(int ano,uint32_t* out,int cap)` |
| [superliga_colombia_runtime.h](src/superliga_colombia_runtime.h) | `int fl26_swiss_col_liga_fechamento(int ano,uint32_t* out,int cap)` |
| [colombia_ascenso_runtime.h](src/colombia_ascenso_runtime.h) | `int fl26_swiss_col_virada(int ano,uint32_t* out,int cap)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_confed(const uint16_t* v, int n)` |
| [copa_argentina_runtime.h](src/copa_argentina_runtime.h) | `int fl26_swiss_copa_argentina_fechamento(int ano,uint32_t* out,int cap)` |
| [copa_equador_runtime.h](src/copa_equador_runtime.h) | `int fl26_swiss_copa_ecuador_fechamento(int ano,uint32_t* out,int cap)` |
| [copa_peru_runtime.h](src/copa_peru_runtime.h) | `int fl26_swiss_copa_peru_acessos(int ano,uint32_t* out,int cap)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_cqleague(const uint32_t* v, int n)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_cquad(const uint32_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `uint32_t fl26_swiss_cup_winner(uint16_t reg)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_cupdays(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_cupdraw(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_cwc(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_datedays(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_datelike(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_dateshift(const uint16_t* v, int n)` |
| [equador_2027_runtime.h](src/equador_2027_runtime.h) | `int fl26_swiss_ec27_fechamento(int ano,uint32_t* out,int cap)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_ec_table(uint16_t reg, int year, uint32_t* out, uint8_t* played, int capacity)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_european(const uint16_t* ids, int n)` |
| [federal_a_runtime.h](src/federal_a_runtime.h) | `int fl26_swiss_federal_movimentos(int ano,uint32_t* out,int cap)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_first(const uint32_t* v, int n)` |
| [abertura_continental.h](src/abertura_continental.h) | `int fl26_swiss_first_entry(const uint32_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_gsplits(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_gzone(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_install(uint64_t exe_base, const uint16_t* regs, int nregs)` |
| [interior_runtime.h](src/interior_runtime.h) | `int fl26_swiss_interior_inscritos(const uint32_t* v,int n)` |
| [interior_runtime.h](src/interior_runtime.h) | `int fl26_swiss_interior_movimentos(int ano,uint32_t* out,int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_july(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_kcup(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_keep_closure(const uint32_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_kept_table(uint32_t reg, int max_age, uint32_t* out, int cap)` |
| [fl26swiss.c](src/fl26swiss.c) | `uint32_t fl26_swiss_kept_winner(uint32_t reg, int max_age)` |
| [fl26swiss.c](src/fl26swiss.c) | `void fl26_swiss_ko_tick(void)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_leagues(const uint16_t* ids, int n)` |
| [liga3_runtime.h](src/liga3_runtime.h) | `int fl26_swiss_liga3_movimentos(int ano,uint32_t* out,int cap)` |
| [listas_internas.h](src/listas_internas.h) | `int fl26_swiss_lista_fora(const uint32_t* v, int n)` |
| [listas_internas.h](src/listas_internas.h) | `int fl26_swiss_lista_menu(const uint32_t* v, int n)` |
| [listas_internas.h](src/listas_internas.h) | `int fl26_swiss_lista_ordem(const uint32_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_log(char* out, int cap)` |
| [liga_profesional_runtime.h](src/liga_profesional_runtime.h) | `int fl26_swiss_lpf_descensos(int ano,uint32_t* saida,int cap)` |
| [liga_profesional_runtime.h](src/liga_profesional_runtime.h) | `int fl26_swiss_lpf_fechamento(int ano,uint32_t* saida,int cap)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_lphase(const uint32_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_lphase_name(uint32_t reg, const char* name)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_lpre(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_lpre_alt(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_lpre_flags(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_lpre_reseed(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_lpre_single(const uint16_t* v, int n)` |
| [primera_nacional_runtime.h](src/primera_nacional_runtime.h) | `int fl26_swiss_nacional_fechamento(int ano,uint32_t* out,int cap)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_nations(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_nocarry(const uint16_t* v, int n)` |
| [ofi_b_runtime.h](src/ofi_b_runtime.h) | `int fl26_swiss_ofi_b_ascensoes(int ano,uint32_t* ids,int cap)` |
| [ofi_a.h](src/ofi_a.h) | `int fl26_swiss_ofi_qualificados(uint32_t rid,int ano,uint32_t* out,int cap)` |
| [copa_pais_elencos_runtime.h](src/copa_pais_elencos_runtime.h) | `int fl26_swiss_pais_elencos(void)` |
| [copa_pais_trofeu.h](src/copa_pais_trofeu.h) | `int fl26_swiss_pais_fechamento(int ano,uint32_t* out,int cap)` |
| [copa_pais_elencos_runtime.h](src/copa_pais_elencos_runtime.h) | `int fl26_swiss_pais_lista(const uint32_t* v,int n)` |
| [copa_pais_tick.h](src/copa_pais_tick.h) | `int fl26_swiss_pais_ref(const uint32_t* v,int n)` |
| [primera_c_native.h](src/primera_c_native.h) | `int fl26_swiss_pb_descensos(int ano,uint32_t* ids,int cap)` |
| [primera_b_turno_agenda.h](src/primera_b_turno_agenda.h) | `int fl26_swiss_pb_turno(const uint32_t* v,int n)` |
| [primera_b_turno_agenda.h](src/primera_b_turno_agenda.h) | `int fl26_swiss_pb_turno_sede(uint32_t id,uint32_t h,uint32_t v)` |
| [primera_c_native.h](src/primera_c_native.h) | `int fl26_swiss_pc_promovidos(int year,uint32_t* ids,int cap)` |
| [liga2_finais.h](src/liga2_finais.h) | `int fl26_swiss_pe1_descensos(int ano,uint32_t* ids,int cap)` |
| [liga1_runtime.h](src/liga1_runtime.h) | `int fl26_swiss_pe1_fechamento(int ano,uint32_t* ids,int cap)` |
| [liga2_finais.h](src/liga2_finais.h) | `int fl26_swiss_pe2_fechamento(int ano,uint32_t* ids,int cap)` |
| [copa_peru_locais_runtime.h](src/copa_peru_locais_runtime.h) | `int fl26_swiss_peru_etapa(const uint32_t* v,int n)` |
| [copa_peru_locais_runtime.h](src/copa_peru_locais_runtime.h) | `int fl26_swiss_peru_etapa_fechamento(int ano,unsigned origem,uint32_t* v,int max)` |
| [copa_peru_grupos_runtime.h](src/copa_peru_grupos_runtime.h) | `int fl26_swiss_peru_grupos(const uint32_t* dados,int n)` |
| [peru_inferiores_runtime.h](src/peru_inferiores_runtime.h) | `int fl26_swiss_peru_inferiores(int ano,uint32_t* out,int cap)` |
| [peru_inferiores_runtime.h](src/peru_inferiores_runtime.h) | `int fl26_swiss_peru_inscritos(const uint32_t* v,int n)` |
| [promocional_runtime.h](src/promocional_runtime.h) | `int fl26_swiss_promocional_fechamento(int ano,uint32_t* out,int cap)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_promoted(uint32_t reg, uint32_t* out, int cap)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_promoted_year(uint32_t reg, uint32_t year, uint32_t* out, int cap)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_qrounds(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_rcal(const uint16_t* v, int n)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_rshape(const uint32_t* v, int n)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_sdko(const uint32_t* v, int n)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_sdko_last32(uint32_t year, uint32_t* out, int cap)` |
| [brasil_engine.h](src/brasil_engine.h) | `int fl26_swiss_season_year(void)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_seasonsum(const uint16_t* v, int n)` |
| [simon_tabelas.h](src/simon_tabelas.h) | `int fl26_swiss_simon_finalistas(int ano,uint32_t* ids,int cap)` |
| [simon_santa_cruz.h](src/simon_santa_cruz.h) | `int fl26_swiss_simon_santa_cruz(const uint32_t* v,int n)` |
| [simon_tabelas.h](src/simon_tabelas.h) | `int fl26_swiss_simon_virada(int ano,uint32_t* ids,int cap)` |
| [adesoes.h](src/adesoes.h) | `int fl26_swiss_sp_adesoes(const uint32_t* v,int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_splits(const uint16_t* v, int n)` |
| [selecoes_regionais_runtime.h](src/selecoes_regionais_runtime.h) | `int fl26_swiss_sr_fase(const uint32_t* v,int n)` |
| [selecoes_regionais_runtime.h](src/selecoes_regionais_runtime.h) | `int fl26_swiss_sr_filiacao(const uint32_t* v,int n)` |
| [selecoes_regionais_ofi.h](src/selecoes_regionais_ofi.h) | `int fl26_swiss_sr_ofi(const uint32_t* v,int n)` |
| [selecoes_regionais_runtime.h](src/selecoes_regionais_runtime.h) | `int fl26_swiss_sr_procedurais(const uint32_t* v,int n)` |
| [selecoes_regionais_ufi.h](src/selecoes_regionais_ufi.h) | `int fl26_swiss_sr_ufi(const uint32_t* v,int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `void fl26_swiss_stats(uint32_t* out5)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_stcup(const uint16_t* v, int n)` |
| [fl26swiss.c](src/fl26swiss.c) | `int fl26_swiss_stcup_area(const uint32_t* v, int n)` |
| [tarija_carreira.h](src/tarija_carreira.h) | `int fl26_swiss_tarija_ascenso(const uint32_t* v,int n)` |
| [tradicion_runtime.h](src/tradicion_runtime.h) | `int fl26_swiss_tradicion_fecho(int ano,uint32_t* out,int cap)` |
| [trfa_chaves.h](src/trfa_chaves.h) | `int fl26_swiss_trfa_abertura(int ano,uint32_t* out,int cap)` |
| [trfa_chaves.h](src/trfa_chaves.h) | `int fl26_swiss_trfa_access(int year,uint32_t* federal,uint32_t* interior)` |
| [trfa_2027_runtime.h](src/trfa_2027_runtime.h) | `int fl26_swiss_trfa_acessos_interior(int ano,uint32_t* out,int cap)` |
| [trfa_tabelas.h](src/trfa_tabelas.h) | `int fl26_swiss_trfa_classify(int year,unsigned region,unsigned round, uint32_t* out,int cap)` |
| [fl26swiss.c](src/fl26swiss.c) | `void fl26_swiss_uecl(const uint32_t* clubs, int n)` |
| [primera_auf_runtime.h](src/primera_auf_runtime.h) | `int fl26_swiss_ur1_descensos(int ano,uint32_t* out,int cap)` |
| [primera_auf_runtime.h](src/primera_auf_runtime.h) | `int fl26_swiss_ur1_fechamento(int ano,uint32_t* out,int cap)` |
| [segunda_auf_runtime.h](src/segunda_auf_runtime.h) | `int fl26_swiss_ur2_acessos(int ano,uint32_t* out,int cap)` |
| [futve_finais_runtime.h](src/futve_finais_runtime.h) | `int fl26_swiss_ven_elite(int ano,uint32_t* ids,int n)` |
| [brasil_regional.h](src/brasil_regional.h) | `int fl26_swiss_ven_table(uint16_t reg,int year,uint32_t* out,uint8_t* played,int capacity)` |
| [fl26swiss.c](src/fl26swiss.c) | `int qa_ccc_lookup(unsigned reg)` |
| [fl26swiss.c](src/fl26swiss.c) | `int qa_ccc_parse(const uint16_t* v, int n)` |
