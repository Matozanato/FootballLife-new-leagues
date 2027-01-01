# Bezinha paulista, bancada de 27/11/2026

Os 24 participantes do Campeonato Paulista Sub-23 Segunda Divisão de 2026 têm identificação de clube. A extensão acrescenta os 22 ausentes e inscreve 490 jogadores nominados em súmula oficial. Independente de Limeira (76994) e América de Rio Preto (76769), promovidos na edição, já ocupam duas das 16 inscrições da A4 no mundo vigente, CID 814 e RID 12. [Regulamento e participantes da FPF](https://futebolpaulista.com.br/Repositorio/Noticia/32052/1295_1.pdf) · [Decisão e acessos, FPF](https://futebolpaulista.com.br/Noticias/Detalhe.aspx?Noticia=33061)

## Clubes e elencos

`clubes.json` organiza os quatro grupos de seis na ordem do regulamento, com Team ID, rótulo da súmula, nome de exibição, nome completo, município e sigla. A conciliação considerou o Team.bin do mundo vigente, o do GigaPack histórico, as bases MARFUT 2400 e CONMEBOL e 39 exportações históricas de times. A identidade exigiu compatibilidade de nome e localidade. Grêmio Catanduvense (Catanduva), Rio Preto (São José do Rio Preto), Audax Rio, Santa Fé de Pernambuco e Inter de Limeira são exemplos de cruzamentos em que a cidade, a denominação ou os dois distinguem entidades. São Carlos FL e São Carlos FC aparecem nas súmulas com os mesmos 19 registros no elenco inicial e correspondem à mesma inscrição oficial.

Os Team IDs 77700–77721, técnicos 275000–275021 e duas táticas por clube (48000–48043) têm alocação estável. Cada clube recebe até 45 posições de identidade para jogadores e vínculos com início em 245000 e 230000, respectivamente. A ordem dos registros FPF no recorte congelado define esses IDs. Novas versões da fonte precisam conservar essa ordem ou migrar explicitamente a correspondência. O gerador verifica unicidade nas tabelas, o identificador reduzido a 14 bits das cores e a composição da A4 antes de gravar.

As 150 súmulas trazem 738 inscrições distintas **por clube e registro FPF**. A bancada seleciona 16 a 23 atletas por equipe nova, identificados pelo nome efetivamente impresso, com prioridade à primeira presença no torneio. Os 75 casos em que o nome cruza um cadastro já vinculado ou uma identidade ambígua ficam no relatório de conciliação. São casos para revisão individual. A coluna da FPF pode truncar nomes compridos. As datas, os gols do placar ao fim do segundo tempo e as camisas impressas têm fonte por jogo. Quando duas camisas coincidem no recorte de uma temporada, o CSV conserva os números impresso e aplicado. As súmulas 105 e 114 relacionam dez e nove titulares do Catanduvense, respectivamente.

Os nomes e inscrições são documentados. Idade, nacionalidade, atributos físicos e técnicos e a maior parte das posições são provisórios. A camisa 1 de titular dá a primeira referência de goleiro, e a 12 serve para inferência quando necessário. A referência técnica vem do Independente. Vinte dos 22 novos técnicos têm nome em súmula. Santacruzense e Catanduvense usam identificações provisórias. [Súmula inicial](https://conteudo.fpf.org.br/sumulas/2026/74104/1.pdf) · [Súmula 105](https://conteudo.fpf.org.br/sumulas/2026/74104/105.pdf) · [Súmula 114](https://conteudo.fpf.org.br/sumulas/2026/74104/114.pdf)

## Grade e limite nativo

`sumulas_2026.json` registra as 150 partidas com rodada, mandante, visitante, data, estádio, placar aos 90 minutos e fonte. São 120 jogos de grupos em dez rodadas, 16 das oitavas, oito das quartas, quatro das semifinais e dois da decisão. O América venceu a ida por 2–0. O Independente ganhou a volta por 4–1 e o título. O arquivo separa os resultados históricos das simulações de temporadas alternativas. [Final, ida](https://conteudo.fpf.org.br/sumulas/2026/74104/149.pdf) · [Final, volta](https://conteudo.fpf.org.br/sumulas/2026/74104/150.pdf)

O teste recompila `brasil_grid.h` do patch brasileiro, alimenta o escritor nativo com os 24 Team IDs em ordem inversa e compara seus 120 pares escritos, mandos e rodadas com a FPF. Repetir um participante na mesma rodada é recusado. A prova usa uma matriz local vazia com RID 1 de ensaio. Os 1.023 RIDs principais do mundo vigente têm dono e o contrato do escritor de grades aceita somente RIDs de 1 a 1022. A prova permite aplicar a grade quando houver dono adequado para a inscrição, mas a carreira ainda precisa de uma entrada própria, vínculo de calendário, progressão e persistência para a quinta divisão. A bancada preserva os registros e os calendários vigentes. A3, A4, torneios regionais e saves não foram acionados. [Inventário e prova de capacidade](../capacidade/STATUS.md)

## Entrada no gerador

Na raiz do projeto, estes comandos criam uma extensão, validam os vínculos e executam as provas. Os destinos devem ser novos. O primeiro comando aceita `--base CAMINHO` para receber uma bancada já montada com as seleções.

```powershell
python -X utf8 -B expansao/bezinha/montar.py .work/bezinha-db .work/elencos-bezinha.csv
python -X utf8 -B expansao/expandir.py --candidato .work/bezinha-db
python -X utf8 -B expansao/bezinha/test_bezinha.py -v
```

A integração em Python usa `bezinha.montar.montar(base_completa, extensao_nova, csv_novo)` e em seguida `expandir.assemble(base_completa, extensao_nova, proxima_base)`. A base completa resolve as quatro tabelas inalteradas. A extensão contém as seis tabelas modificadas (Team, Coach, Player, PlayerAssignment, Tactics e TacticsFormation) e o cabeçalho de capacidade da receita. O CSV e seu JSON irmão ficam ao lado da extensão para auditoria. A atualização das cores ou uniformes e a cópia de arquivos extras do mundo pertencem ao montador central. O coletor opcional `coletar.py` lê novamente os PDFs públicos da FPF e requer `pypdfium2`. A montagem offline lê os dados congelados.

Os 22 PNGs em `escudos/{team_id}.png` estão prontos para o redimensionamento do seletor. [Manifesto de origens, dimensões e SHA-256](escudos/origens.json). As imagens vêm da marca exibida na página de bilheteria de cada clube na Sou da Liga, com fundos e proporções de origem. A marca do Flamengo de Guarulhos era SVG e foi rasterizada. As simulações, validações binárias e testes do escritor C ocorreram em bancada. A seleção visual e a virada de temporada no executável permanecem sem teste.
