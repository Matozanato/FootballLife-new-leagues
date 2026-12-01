# FL Mod Studio 0.4.1 — início rápido (FL26 e FL27)

> [English](../en/quick-start-0.4.1.md) · [hrvatski](../hr/quick-start-0.4.1.md) · [español](../es/quick-start-0.4.1.md) · **português** · [français](../fr/quick-start-0.4.1.md)

Tudo o que você precisa para começar com a 0.4.1, em ordem. A 0.4.1 é uma atualização de correções
da 0.4.0. Cada página e opção em detalhe está no [guia de uso](mod-studio-guide.md); um zip de
mundo pronto está em [Instalar um pacote pronto](install-a-pack.md). Vem da 0.3.0 ou anterior?
Leia também o [início rápido da 0.4.0](quick-start-0.4.0.md).

## 1. Antes de atualizar

- **Guarde uma cópia da sua pasta de saves e da sua pasta antiga do Mod Studio**, como sempre.
- **Depois de atualizar, instale os módulos de novo: 1. Início → Instalar agora.** Muitas
  correções estão nos nossos módulos dentro do jogo.
- **FL27: saves de League mode e Cup mode feitos com a 0.4.0 não carregam na 0.4.1.** Comece a
  liga ou a copa de novo. **As carreiras da Master League não são afetadas.**
- **Uma carreira em andamento fica com o que o save dela tem.** Os campeonatos, copas e clubes
  novos de um mundo atualizado chegam só numa Master League nova.
- **Football Life 2027: atualização 1.2.** A 0.4.1 foi testada no FL27 com a atualização 1.2.

## 2. Pegue a 0.4.1

**Você tem a 0.4.0 ou a 0.3.0:** **Ajuda → Procurar atualizações...** → **Baixar e instalar**. O
Mod Studio fecha, coloca os arquivos novos na pasta dele e abre de novo.

**Primeira vez, ou na mão:** baixe `FL26ModStudio-0.4.1.zip` da
[última versão](https://github.com/Matozanato/FootballLife-new-leagues/releases/latest)
(md5 `d65f0bf516d9086fe703e92e0ca387a0`) e descompacte numa pasta só dele (por exemplo
`Documents\FL26 Mod Studio`). Não rode de dentro do zip, e deixe `_internal` e `pack` junto do
`FL26ModStudio.exe`. Clique duas vezes em `FL26ModStudio.exe`. Se o Windows disser "O Windows
protegeu o computador": **Mais informações** → **Executar assim mesmo**. Suas configurações,
mundos e receitas estão em `%APPDATA%\FL26ModStudio`, então continuam.

**Escolha o jogo:** **5. Configurações → Procurar...** → a pasta com `FL_2026.exe` (FL26) ou
`FL_2027.exe` (FL27), não `SiderAddons` → **Usar esta pasta**. Na primeira vez o Mod Studio
descompacta as tabelas do jogo: um ou dois minutos, espere.

## 3. Seu mundo depois de atualizar

1. **1. Início → Instalar agora** (os módulos da 0.4.1).
2. Um mundo que você mesmo constrói: **2. Meu mundo → Construir e instalar** uma vez. As correções
   do Build chegam ao seu mundo no próximo Build dele.
3. Carregue a sua carreira e continue jogando (FL27 League mode e Cup mode: comece de novo,
   seção 1).

Um mundo pronto de um zip (GigaPack, um Modpack) não precisa de Build. Quando o autor dele te der
uma versão nova, instale o zip novo do mesmo jeito que da primeira vez (seção 4).

## 4. GigaPack (Football Life 2027)

GigaPack by MatoZanato 1.0 é um mundo pronto para o **Football Life 2027**: 317 ligas e 5.239
clubes, num zip só, instalado pelo Mod Studio, sem Build. Downloads, md5, o que ele ainda não faz e
os problemas conhecidos: [GigaPack](../../docs/gigapack.md) (em inglês).

Em resumo (FL27 com a atualização 1.2; feche antes o jogo e o launcher dele):

1. Mod Studio 0.4.1, e a pasta do jogo com `FL_2027.exe` (seção 2).
2. Não descompacte o GigaPack. **1. Início → Importar um zip de mundo** → escolha
   `GigaPack-1.0.zip` → **Instalar o mundo**. Espere **Pronto para jogar**. Se disser **Quase
   pronto**, ele lista o que corrigir.
3. O botão verde **Iniciar o jogo** no Mod Studio (ou o launcher do FL27, não o `FL_2027.exe`
   direto) → **Master League** → **New game**. Só uma Master League nova recebe as ligas novas.

Algo não deu certo? [Erros mais comuns com o GigaPack](../../docs/gigapack.md#most-common-mistakes) (em inglês): zip descompactado, uma carreira antiga, a pasta errada, um download incompleto.

## 5. Novidades da 0.4.1, e onde encontrar

| O quê | Onde |
|---|---|
| FL27: saves de League mode e Cup mode carregam de novo (comece-os de novo depois de atualizar) | — |
| A página Campeonatos encontra campeonatos também por país, e cada continente abre e fecha sozinho | **2. Meu mundo → Campeonatos**, o campo **Buscar campeonatos ou países** |
| CONMEBOL: **Atribuir vagas de qualificação automaticamente** (as vagas da Colômbia vêm da temporada inteira) | **2. Meu mundo → Copas → Continental → CONMEBOL → Classificação** |
| O módulo de outro mod que para um dos nossos aparece pelo nome, com o que fazer | **1. Início** e **4. Ferramentas → Diagnóstico**; ligue ou desligue módulos em **4. Ferramentas → Módulos Lua** |
| A verificação de pronto nomeia um pacote de chuteiras ou luvas listado abaixo de um mundo | **1. Início** |

E muitas correções do que vocês reportaram: o time do mês num mundo grande, atacantes no banco de
um clube novo, uniformes (Kit Server, Slotkits, os seus uniformes), campeonatos divididos, rostos
de todos os jogadores novos e mais. Tudo, com quem reportou:
[changelog 0.4.1](../../docs/changelog/changelog-0.4.1.md) (em inglês).

## 6. Algo deu errado?

1. **4. Ferramentas → Diagnóstico → Rodar as verificações → Copiar um relatório.**
2. No nosso [Discord](https://discord.gg/StQqtk3G3M): **#support** → **Open a support ticket** na
   mensagem fixada, com o relatório, um print da tela, `sider.log` e `sider.ini` (o menu **Jogo**
   abre os dois).

Problemas conhecidos: [problemas conhecidos](../../docs/known-issues.md#open-in-mod-studio-041-2026-11-28) ·
o que mudou: [changelog 0.4.1](../../docs/changelog/changelog-0.4.1.md) ·
perguntas comuns: [FAQ](../../docs/faq.md)
