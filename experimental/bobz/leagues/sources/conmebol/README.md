# Argentina, Venezuela, Colômbia e copas da CONMEBOL

Esta bancada lê os clubes e inscrições da instalação FL27 Brasil. Os apuradores recebem resultados de partidas e devolvem IDs de equipes. A conexão com resultados e tabelas de uma carreira em execução ainda está pendente.

## O que pode ser reproduzido

Na raiz do projeto, execute o teste com a pasta LiveCPK do mundo e a receita do Sider. A instalação é aberta para leitura.

```powershell
python -B expansao/conmebol/test_conmebol.py "<game>/SiderAddons/livecpk/_FL26Brasil" "<game>/SiderAddons/modules/fl26world.txt"
```

| País ou competição | Comportamento verificado | Limite observado |
|---|---|---|
| Argentina | As zonas A e B da Primera Nacional em 333/334 e a Primera B em 335 têm os 58 clubes do levantamento do PR. O leitor cruza ID NewLife, nome e país no histórico do GigaPack e no Team.bin vigente. O apurador da Nacional produz a final pelo primeiro acesso, as chaves sucessivas do Reducido, o segundo acesso e os quatro descensos. | Entre os 385 registros argentinos de todas as divisões incluídas no PR, 63 têm candidato único e 322 continuam sem correspondência demonstrada. Os promovidos do Regional e os cadastros ausentes dependem de evidência de identidade. O filtro original do PR removeria 93 lphase, 96 lpname, 81 jline e 26 vagas continentais do mundo. |
| Venezuela | O teste original de 2026 monta o mundo independente com quadrangulares, cruza os campeões semestrais e verifica o campeão absoluto. Para 2027 o apurador recebe os confrontos, ordena o mando da volta e resolve título direto ou Final Absoluta conforme os campeões das etapas. | Todos os 12 conjuntos de identificadores do exemplo conflitam com registros da instalação. A edição 2027 já prevê eliminatórias depois de cada fase regular. O anúncio da Liga não define os cruzamentos de chave em detalhe. |
| Colômbia | A apuração processa 420 partidas em sete fases de 2026, os campeões semestrais e o campeão da Copa. Há duas vagas diretas e duas para a Fase 2 da Libertadores, quatro para a primeira fase da Sul-Americana e tratamento dos campeões continentais adicionais. Três simulações com resultados diferentes passaram. | A receita atual soma apenas 168 e 169 em 119 e usa duas saídas deste regulamento. Os resultados das eliminatórias, a elegibilidade após descenso e a Copa precisam chegar ao apurador. A vaga de Libertadores F2 que o exemplo do PR dá ao campeão da Copa conflita com a DIMAYOR para 2027. |
| Libertadores e Sul-Americana | Os 91 inscritos iniciais de 2026 são IDs distintos presentes no Team.bin. Os vencedores das fases 1 e 2 alimentam a fase seguinte. Os quatro perdedores da Fase 3 completam os grupos da Sul-Americana. O replay da carreira QA anterior reproduziu exatamente os dois campos de 32 clubes. Nas eliminatórias de grupos, os terceiros da Libertadores recebem a ida e os segundos da Sul-Americana recebem a volta, em ordem de desempenho. | Esse replay usa resultados históricos da carreira de teste. A abertura de 2026 não deve ser repetida em cada nova temporada. A fonte do PR 147 recusa qualquer dia a partir de 182 no caminho de passagem ao mata-mata. Com voltas nos dias 202/209, o próprio teste de dia impediria a passagem às oitavas. |

O regulamento argentino da Primera Nacional vem do Boletim 6823. O Federal A tem regulamento próprio. Os valores do PR marcados para confirmação continuam sem aprovação para uso em viradas. [Primera Nacional, AFA](https://assets1.afa.com.ar/2026/Lau/Boletin-Especial-6823---Reglamento-del-Campeonato-de-Primera-Nacional-2026.pdf) · [Federal A, AFA](https://assets1.afa.com.ar/2026/BOLETINES/14-REGLAMENTO-FEDERAL-A-2026-14.04.26.pdf)

A Liga FUTVE descreve os quadrangulares em 2026 e aprovou duas fases regulares de treze rodadas seguidas de eliminatórias de ida e volta para 2027. [FUTVE 2026](https://ligafutve.org/quiero-ser-campeon-llega-para-ponerle-tambor-al-futbol-venezolano/) · [FUTVE 2027](https://ligafutve.org/clubes-aprueban-el-formato-de-competicion-de-la-temporada-2027-de-la-liga-futve/)

A apuração colombiana segue os artigos 27 a 31 do regulamento da liga e a vaga continental da Copa. Os outros dois ciclos de teste reutilizam a política de 2026 com novos resultados para exercitar o cálculo e a persistência. [DIMAYOR, Liga](https://dimayor.com.co/wp-content/uploads/2026/04/REGLAMENTO-LIGA-2026-V0.pdf) · [DIMAYOR, Copa](https://dimayor.com.co/wp-content/uploads/2026/04/REGLAMENTO-COPA-2026-V5.pdf)

A estrutura dos grupos e as transferências entre copas usam os manuais de clubes. O arquivo de inscrições traz as chaves da Fase 2 na ordem C1 a C8. [Libertadores](https://cdn.conmebol.com/wp-content/uploads/2025/12/CL-2026-Manual-de-Clubes-ESP-Feb26.pdf) · [Sul-Americana](https://cdn.conmebol.com/wp-content/uploads/2025/12/CS-2026-Manual-de-Clubes-ESP-Feb26.pdf)

### Repescagem da Sul-Americana em julho

O PR 147 desloca as pernas para os dias internos 202 e 209. A rotina nativa do mesmo PR encerra a tentativa de montar as oitavas no dia 182. A referência do PR 168 mantém essa condição e guarda os oito campeões de grupo pelo contador de temporada que muda em julho. Assim, mesmo quando as duas pernas terminam e os oito campeões foram guardados antes de julho, a janela impede a apuração.

`147-repescagem.patch`, aplicado à fonte pública do PR 168 (962b5bea), usa a data da volta para distinguir os calendários e preserva o ano esportivo dos oito campeões entre grupos, repescagem e oitavas. A regressão percorre 2026–2030 e diferencia o dia anterior à volta, o dia da volta, a virada de julho e o calendário anterior à mudança. O código de leitura das oito chaves e a inscrição das oitavas continuam os da referência. Essa alteração de fonte ainda depende da integração em fonte correspondente ao binário da beta e de comprovação de resultados, datas e avanço no jogo.

```powershell
python -B expansao/conmebol/verificar_147.py .work/exp-168/tools/native .work/zig-0.15.2/ziglang/zig.exe .work/exp-conmebol
```

## Entrada pelo núcleo

1. Passe os IDs já conciliados e os resultados encerrados para `argentina.primera_nacional`, `colombia.classificar` ou `continentais.apurar_abertura_2026`. Para a repescagem continental, `continentais.playoffs` recebe os grupos ordenados e as listas dos terceiros e segundos por desempenho. Para a FUTVE, as partidas de ida e volta usam a ordem fornecida pela tabela regular ou anual correspondente.
2. `fechamentos.registrar` e `recuperar` usam um UUID estável de carreira, o SHA-256 dos bytes do snapshot, a edição esportiva e a competição. No replay o mesmo resultado é idempotente. Outro resultado para a mesma chave é recusado. O teste restaura três snapshots em ordem inversa e isola duas carreiras. Para integração será preciso obter a identidade da carreira e o snapshot de save no ponto de gravação já usado pelo núcleo.
3. Os 1.023 RIDs primários estão ocupados. Um transplante de competições precisa mapear CID, RID, réplicas, calendário e consumidores conjuntamente. Use `auditar.py` para repetir a inspeção antes de integrar. `verificacao.json` registra a receita, clubes e conflitos observados. O conjunto `argentina2026.json` vem do PR 171 e os IDs do NewLife foram cruzados com o ledger local.

Os testes originais de regras e tamanhos do PR 171 passaram. Para o PR 155 passaram montagem, playoffs, Final Absoluta, calendário CONMEBOL e persistência. O teste nativo de palmarés precisou da declaração Windows de `_getpid` na compilação do próprio teste. Para o PR 164 passaram 15 testes de vagas e o teste nativo de soma. A compilação e os logs dessas execuções estão na bancada local `.work/exp-conmebol`. O teste offline deste diretório e a receita ativa verificam a camada que poderá ser integrada. A integração de DLL, viradas, menus e gravações em carreira continuam por validar. [PR 171](https://github.com/Matozanato/FootballLife-new-leagues/pull/171) · [PR 155](https://github.com/Matozanato/FootballLife-new-leagues/pull/155) · [PR 164](https://github.com/Matozanato/FootballLife-new-leagues/pull/164) · [PR 147](https://github.com/Matozanato/FootballLife-new-leagues/pull/147) · [PR 134](https://github.com/Matozanato/FootballLife-new-leagues/pull/134)
