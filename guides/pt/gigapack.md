# GigaPack: instale, jogue, mude

> [English](../en/gigapack.md) · [hrvatski](../hr/gigapack.md) · [español](../es/gigapack.md) · **português** · [français](../fr/gigapack.md)

GigaPack by MatoZanato é um mundo pronto para o **Football Life 2027**: 317 ligas e 5.239 clubes,
com uniformes, escudos, logos e placares. Ele entra no jogo pelo **FL Mod Studio**. Tudo o que você
precisa está nesta página, em ordem. **Leia cada passo até o fim antes de clicar.** Se você vir
algo diferente do que diz **Você deve ver**, pare e olhe em [7. Erros mais comuns](#7-erros-mais-comuns).

> **As três regras que o pessoal mais quebra:**
> 1. **Não descompacte o GigaPack.** O Mod Studio lê o zip sozinho.
> 2. **Comece uma Master League NOVA** (New game). Continue numa carreira antiga nunca recebe as
>    ligas novas.
> 3. **Inicie o jogo pelo botão verde Iniciar o jogo do Mod Studio** (ou pelo launcher do FL27), não
>    com dois cliques no `FL_2027.exe`.

## 1. O que você precisa

- **Football Life 2027 com a atualização 1.2**, no Windows. Abra uma vez até o menu principal e
  feche. (O Mod Studio 0.4.1 foi testado na 1.2.) O GigaPack é só para o FL27, não para o Football
  Life 2026.
- **Espaço livre:** o zip tem uns 6,3 GB, e instalado o mundo ocupa mais uns 7,5 GB no disco do
  jogo. Deixe pelo menos 15 GB livres lá.
- **Dois downloads** (os dois grátis):

| Arquivo | Link | md5 |
|---|---|---|
| FL Mod Studio 0.4.1 | [Versão no GitHub](https://github.com/Matozanato/FootballLife-new-leagues/releases/tag/modstudio-0.4.1) (`FL26ModStudio-0.4.1.zip`) | `d65f0bf516d9086fe703e92e0ca387a0` |
| GigaPack 1.0 | [MediaFire](https://www.mediafire.com/file/f6vthj3k0i0gers/GigaPack-1.0.zip/file) | `bbe4637e1bf1e7e49400869fcdb812d1` |

Os únicos downloads oficiais são estes e o post do GigaPack no nosso
[Discord](https://discord.gg/StQqtk3G3M). Se você pagou pelo GigaPack, foi enganado.

**O download está completo?** Clique com o botão direito em `GigaPack-1.0.zip` → **Propriedades**:
o tamanho tem que ser uns **6,28 GB** (6.750.536.745 bytes). Menos que isso quer dizer que o
download parou: baixe de novo. Para ter certeza, abra o **Prompt de Comando** (Command Prompt) na
pasta do zip e digite `certutil -hashfile GigaPack-1.0.zip MD5`: tem que aparecer
`bbe4637e1bf1e7e49400869fcdb812d1`.

## 2. Instale o Mod Studio

1. Feche o jogo e o launcher dele.
2. Clique com o botão direito em `FL26ModStudio-0.4.1.zip` → **Extrair Tudo...** → **Extrair**,
   numa pasta só dele (por exemplo `Documents\FL26 Mod Studio`). Este zip (o Mod Studio) você
   descompacta SIM; o GigaPack não.
3. Abra essa pasta e clique duas vezes em `FL26ModStudio.exe`. Não rode de dentro do zip e não tire
   o `FL26ModStudio.exe` da pasta dele (`_internal` e `pack` têm que ficar junto).
4. Se o Windows disser "O Windows protegeu o computador": **Mais informações** → **Executar assim
   mesmo**.

**Você deve ver:** a janela do Mod Studio abre.

**Diga ao Mod Studio onde está o seu jogo:**

1. **5. Configurações** → **Procurar...**.
2. Escolha a pasta que tem o `FL_2027.exe` (a pasta principal do jogo, não `SiderAddons` nem uma
   pasta dentro dela) → **Usar esta pasta**.
3. Na primeira vez o Mod Studio descompacta as tabelas do jogo: um ou dois minutos. Espere.

**Você deve ver:** uma linha verde `Encontrado: FL_2027.exe, Sider em ..., sider.ini.` Se em vez
disso aparecer uma lista com • na frente, ela diz o que está errado com essa pasta: o mais provável
é que você escolheu a errada.

## 3. Instale o GigaPack

1. **1. Início** → **Importar um zip de mundo**.
2. Escolha `GigaPack-1.0.zip` (o próprio zip, do jeito que você baixou) → **Instalar o mundo**.
3. Tinha uma beta do GigaPack? Ele pergunta se substitui: **Sim** (seus saves não são mexidos).
4. **Espere.** É um mundo grande: demora um pouco, e a janela do Mod Studio pode parar de responder
   por um momento. **Não feche**, ela termina sozinha.

**Você deve ver:** `✓ Pronto para jogar: aperte Iniciar o jogo e comece uma Master League nova`, e
uma janela **Pronto para jogar** com uma lista de marcações. Não precisa de Build. Se disser
**Quase pronto**, ele lista o que corrigir: faça o que ele diz.

O Mod Studio também mostra esses passos: **Ajuda** → **Instalar um Modpack, passo a passo**.

## 4. Jogue

1. Clique no botão verde **Iniciar o jogo** no canto de cima à direita do Mod Studio. Espere o menu
   do jogo.
2. **Master League** → **New game** (não Continue).
3. Em **Select Team**, desça: as ligas novas estão debaixo dos seus países. Escolha um clube e
   jogue.

Uma carreira nova demora mais ou menos um minuto a mais para começar do que no jogo sem mods, e
cada dia uns segundos a mais. É normal com 317 ligas.

## 5. Mude o GigaPack (ligas, clubes, jogadores, uniformes)

O GigaPack vem pronto, então primeiro você o torna editável. Depois muda e constrói de novo.
**Faça nesta ordem**: o que você mudar antes do passo 3 não fica.

1. **Feche o jogo.**
2. **2. Meu mundo**: o cartão do GigaPack tem que estar verde (no jogo). Se não estiver, clique em
   **Ativar** no cartão dele.
3. **Torná-lo editável...** no topo de **2. Meu mundo** → **Sim**. O Mod Studio primeiro copia o
   mundo inteiro (então precisa de mais ou menos o mesmo espaço livre de novo), e depois você pode
   mudar.
4. Faça suas mudanças nas abas de **2. Meu mundo**:
   - **Campeonatos**: tire um campeonato (escolha → **Remover**; vários de uma vez: **Mais → Nome do
     mundo e arquivo...**, escolha com Ctrl+clique e depois **Remover**), adicione um ou mude um
     (**Editar campeonato...**).
   - **Clubes**: escolha o campeonato e depois **Editar clube** (nome, escudo, retrato do técnico,
     estádio).
   - **Jogadores**: o **Overall** e o **Nome** de um jogador; **Contratar jogadores...** e
     **Transferir para...** levam jogadores de um clube para outro.
   - **Uniformes** e **Estádios**.

   Nada disso chega ao jogo ainda.
5. Aba **Construção** → **Construir e instalar**. Um mundo deste tamanho leva alguns minutos:
   espere até dizer que terminou. Só então as suas mudanças estão no jogo.
6. **Iniciar o jogo** → **Master League** → **New game**. Uma carreira salva antes fica com o mundo
   com que começou.

O Mod Studio também mostra esses passos: **Ajuda** → **Editar um Modpack, passo a passo**.

**Mudou de ideia?** **4. Ferramentas → Pontos de restauração** tem o GigaPack como ele veio:
**Restaurar esta cópia** deixa ele de novo como mundo pronto.

Cada página e opção em detalhe: [guia de uso](mod-studio-guide.md).

## 6. Atualizações, outro mundo, o jogo sem mods

- **Um Mod Studio novo:** **Ajuda → Procurar atualizações...** → **Baixar e instalar**. Depois
  **1. Início → Instalar agora**.
- **Uma versão nova do GigaPack:** faça [3. Instale o GigaPack](#3-instale-o-gigapack) com o zip
  novo. Ele pergunta se substitui o antigo: **Sim**. Depois uma Master League **nova**.
- **Outro mundo no jogo:** cada mundo é um cartão em **2. Meu mundo**; o verde está no jogo.
  **Ativar** em outro cartão coloca aquele mundo no jogo. Cada mundo guarda as suas carreiras.
- **Voltar ao jogo sem mods:** **Jogo** → **Voltar o Sider para antes do Mod Studio...** Nada é
  apagado. As suas carreiras ficam com o mundo em que foram feitas.

## 7. Erros mais comuns

| O que aconteceu | O que fazer |
|---|---|
| Você descompactou o GigaPack e copiou as pastas dele para o jogo | Apague as pastas que você descompactou e copiou (o Mod Studio não sabe delas), guarde o `GigaPack-1.0.zip` e faça [3. Instale o GigaPack](#3-instale-o-gigapack). Não sabe o que copiou para onde? Abra um ticket (seção 8) antes de apagar qualquer coisa. |
| Não tem ligas novas no Select Team | Você continuou uma carreira antiga. Comece uma Master League **nova** (**New game**). Uma carreira começada antes do GigaPack (ou numa beta do GigaPack) nunca recebe as ligas novas. |
| Você clicou duas vezes no `FL_2027.exe` | Feche o jogo e inicie pelo botão verde **Iniciar o jogo** do Mod Studio (ou pelo launcher do FL27). |
| `... não é um zip de mundo, um pacote de campeonatos nem a NewLife Database` | Você escolheu o arquivo errado ou o zip está quebrado. Confira o tamanho e o md5 ([1. O que você precisa](#1-o-que-você-precisa)) e baixe de novo se não baterem. |
| `Não há espaço para a cópia de ...` | Libere espaço no disco que ele cita e tente de novo. |
| `Não há sider.ini em SiderAddons.` | O Mod Studio está olhando a pasta errada. Em **5. Configurações** escolha a pasta com `FL_2027.exe` ([2. Instale o Mod Studio](#2-instale-o-mod-studio)). |
| A janela do Mod Studio parou de responder durante a instalação | Não feche. Um mundo deste tamanho demora; ela continua sozinha. |
| As suas mudanças não estão no jogo | Você clicou primeiro em **Torná-lo editável...** e no fim em **Construir e instalar**? Depois uma Master League **nova** ([5. Mude o GigaPack](#5-mude-o-gigapack-ligas-clubes-jogadores-uniformes)). |
| **1. Início** diz que outro mod ou uma DLL parou um dos nossos módulos | Faça o que ele diz: ele cita o módulo ou a DLL (por exemplo `dinput8.dll`) e o que tirar da pasta do jogo. |
| O jogo fecha ao abrir | Inicie mais uma vez com **Iniciar o jogo**. Se continuar fechando: **Jogo** → **Iniciar o jogo sem mods (modo seguro)...** para ver se o jogo em si funciona, e depois abra um ticket (seção 8). |
| A sua carreira antiga (de antes do GigaPack) sumiu | Ela fica com o mundo em que foi feita: **2. Meu mundo** → **Ativar** no cartão desse mundo traz ela de volta. |

## 8. Ainda travado?

1. No Mod Studio: **4. Ferramentas → Diagnóstico → Rodar as verificações → Copiar um relatório.**
2. No nosso [Discord](https://discord.gg/StQqtk3G3M): **#support** → **Open a support ticket** na
   mensagem fixada. Mande o relatório, um print, `sider.log` e `sider.ini` (o menu **Jogo** abre os
   dois). Leia primeiro a mensagem fixada: a maioria das respostas está lá.

O que o GigaPack ainda não faz, os problemas conhecidos, o que foi testado e quem fez:
[GigaPack: detalhes e créditos](../../docs/gigapack.md) (em inglês).
