[English](LAB.md) · [Português do Brasil](LAB.pt-BR.md) · [Español](LAB.es.md)

# Promova um clube e monte o jogo de volta

Use Python 3.11 ou posterior em uma cópia limpa da branch engine. Execute os comandos na raiz do repositório. Você pode fazer o exercício sem instalar o Football Life e sem usar elencos ou carreiras salvas.

~~~powershell
python -B verify_offline.py --python-only
Get-Content -Raw rules/example.json | python -IB rules/rules.py
~~~

## Entenda o resultado

O [exemplo](rules/example.json) começa com 99001 e 99002 na primeira divisão. O 99002 cai e o 99003 sobe. Em `[2, 2, 99001, 99003, 99004, 99002]`, os dois primeiros números indicam o tamanho de cada divisão. Os dois seguintes formam a nova primeira divisão. Os últimos compõem a segunda. Na ida, 99001 recebe 99003. Na volta, o mando se inverte.

Faça uma cópia do exemplo. Troque flags por 0 e repita o segundo comando apontando para a cópia. O sistema deve rejeitar a volta. Restaure 512 e altere target para 3. A troca deve falhar porque uma promoção e um rebaixamento mantêm dois participantes. Consulte as [regras de inscrição e calendário](rules/README.md).

## Execute as regras em C

Abra o Developer PowerShell x64 do Visual Studio 2022 com as ferramentas de compilação de C++. Rode `python -B verify_offline.py` na raiz. O [verificador](verify_offline.py) compila onze programas em C numa pasta temporária e executa dez conjuntos de testes em Python. Se o comando cl não for encontrado, abra o terminal de desenvolvimento ou faça só a etapa em Python.

## Monte sua temporada

1. [Criar um mundo e conferir as dez tabelas](WORLD.md) → [capacity/AUDIT.md](capacity/AUDIT.md)
2. [Escolher formatos nacionais e vagas estaduais](countries/README.md) → [native/BRAZIL.md](native/BRAZIL.md)
3. [Sortear copas regionais e conferir as datas](native/verde.h) → [calendar/SEASON.md](calendar/SEASON.md)
4. [Recuperar a copa e trocar clubes entre divisões](persistence/README.md) → [join/README.md](join/README.md)
5. [Distribuir vagas continentais e simular os mundiais](countries/routes_test.c) → [countries/WORLD_CUPS.md](countries/WORLD_CUPS.md)
6. [Compilar os módulos e entender a integração](runtime/README.md) → [native/HOST.md](native/HOST.md)

Os exemplos validam classificação, agendamento e recuperação fora do jogo. A integração depende do módulo principal específico do jogo. Não instale a DLL de teste como módulo do Football Life.

[Testes do comparador de bases](utilities/README.md)

[Enviar o calendário JSON ao motor em C e conferir as partidas](host/README.md)

[Crie e releia duas divisões e uma copa com as ferramentas do Studio](WORLD.md) · [test_pyramid.py](capacity/test_pyramid.py)
