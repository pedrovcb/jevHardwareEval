# jev-hardware-eval

Este repositório foi criado para **uniformizar os testes realizados sobre o
jevos-5 em máquinas diferentes**, permitindo comparar os resultados, sintetizar
as informações obtidas e usá-las no artigo que estamos escrevendo.

Em vez de cada pessoa medir "do seu jeito", todas as máquinas seguem o mesmo
protocolo, os mesmos parâmetros e o mesmo formato de dados. O resultado é um
conjunto de execuções comparáveis, com dados brutos preservados e relatórios
padronizados.

## Por que este repositório existe

Medições isoladas não são comparáveis: latência e memória variam com a CPU, a
quantidade de RAM, o número de threads, a versão do binário e do modelo, a
temperatura e os processos em segundo plano. Este repositório fixa essas
variáveis, registra o que não pôde ser fixado e documenta os desvios.

O objetivo práctico é responder, com dados:

- em quais configurações de hardware o jevos-5 executa decisões de um LLM
  localmente, apenas em CPU, com latência e memória aceitáveis;
- quanto de precisão se perde entre as variantes de quantização;
- até que ponto a ferramenta substitui um serviço em nuvem, dadas as suas
  limitações funcionais.

## Contexto do artigo

Este repositório é o **instrumento de medição** de um artigo de iniciação
científica. Título provisório:

> *Execução Local de Large Language Models: Uma Análise da Ferramenta Jev e seus
> Requisitos de Infraestrutura de Hardware*

O repositório não é o artigo em si: ele coleta os dados, gera os relatórios e
produz as tabelas e figuras que alimentam a escrita.

## O que é testado

- A ferramenta **Jev** executando o modelo **jevos-5**, somente em CPU.
- O Jev **não gera texto**: ele lê o texto de entrada e devolve probabilidades
  para perguntas sim/não, escolha entre opções e pontuação.
- Por isso, tokens por segundo **não se aplica**. Medimos latência por
  requisição, vazão em requisições por segundo, pico de RSS, acurácia e
  paridade entre variantes.
- Variantes consideradas: `openvino_int8`, `gguf_q8_0` e `gguf_q4_k_m`.
- A versão exata do binário e do modelo é fixada em `setup/VERSIONS.md` antes
  de qualquer coleta. O hash do modelo é conferido em `/health`. A forma de
  selecionar a variante ainda é um item `[VERIFICAR]` — veja
  `docs/divergencias.md`.

## O que este repositório não é

- Não é um benchmark de chatbot: o Jev não gera texto.
- Não contém o binário do Jev nem os arquivos de modelo.
- Não substitui o README oficial do Jev; em caso de divergência, o README
  oficial vence e a diferença é registrada em `docs/divergencias.md`.
- Não contém resultados reais até que a coleta seja executada: `results/` está
  vazio.

## Estrutura do repositório

```text
.
├── README.md                  este guia
├── CONTRIBUTING.md            como adicionar uma máquina e contribuir
├── CITATION.cff               metadados de citação
├── pyproject.toml             dependências e configuração do pacote
├── Makefile                   atalhos de instalação, execução e análise
├── data/
│   ├── questions.jsonl        perguntas rotuladas (lote semente)
│   └── texts/                 textos em inglês usados nas perguntas
├── schemas/                   JSON Schema dos metadados, resultados e resumo
├── src/jevbench/
│   ├── cli.py                 linha de comando
│   ├── client.py              cliente HTTP do Jev
│   ├── process.py             sobe/derruba o servidor e amostra RSS
│   ├── sysinfo.py             metadados da máquina
│   ├── stats.py               percentis, bootstrap, Wilson, McNemar
│   ├── io.py                  escrita atômica e validação de JSON
│   ├── experiments/           E1, E2, E3 e E4
│   ├── report/                relatórios, summary.json e comparação
│   └── run_all.py             orquestra uma execução completa
├── analysis/                  agregação, viabilidade, tabelas e figuras
├── results/                   dados brutos de cada execução (vazio por padrão)
├── reports/                   relatórios, tabelas e figuras derivados
├── setup/                     instalação do Jev, versões e checksums
├── docs/                      protocolo, metodologia, teoria e relatórios
└── tests/                     testes unitários, fixtures e golden files
```

## Requisitos

| Item | Requisito |
| --- | --- |
| Python | 3.10 ou superior |
| Sistema | Linux, macOS ou Windows |
| CPU | x86-64 com AVX2 ou Apple silicon |
| RAM | pelo menos ~1 GB livre para o modelo, além do sistema |
| Porta | 8017 livre (padrão do Jev) |
| Rede | necessária apenas para baixar o release do Jev |

O Jev é um binário único; não é necessário Python para executá-lo. O Python é
usado apenas pelo instrumento de medição.

## Instalação

### 1. Ambiente Python

```bash
make setup
```

Isso cria `.venv/` e instala o pacote em modo editável com as dependências de
desenvolvimento (`pytest`, `ruff`).

Para gerar tabelas e figuras depois, instale também o extra de análise:

```bash
.venv/bin/python -m pip install -e ".[analysis]"
```

### 2. Binário e modelo do jevos-5

Preencha primeiro `setup/VERSIONS.md` e `setup/checksums.txt`:

- `setup/VERSIONS.md`: versão do binário, nome dos assets e data de
  congelamento.
- `setup/checksums.txt`: SHA-256 real de cada asset. Os valores `0000...` são
  placeholders; **o instalador falha** se o hash não for substituído.

Depois:

```bash
export JEV_VERSION=jevos-v5
export JEV_ASSET=jev-linux-x64.tar.gz
export JEV_MODEL_ASSET=jevos-v5-openvino-int8.zip
make jev
export PATH="$PWD/bin:$PATH"
```

O script é idempotente: se `bin/jev` já existe, ele não baixa de novo. Use
`JEV_FORCE=1 make jev` para reinstalar. O modelo é extraído em `bin/model/`,
que é o diretório padrão ao lado do binário; para mantê-lo em outro lugar,
informe `--model-dir` na execução.

Se o modelo não estiver ao lado do binário, informe o diretório na execução com
`--model-dir`.

### 3. Conferir a máquina

```bash
jevbench sysinfo --machine C1
```

A saída mostra CPU, núcleos físicos/lógicos, flags, RAM, sistema, energia e
governor. Confira se AVX2 está presente e se a máquina está na tomada.

## Como rodar os testes

### Caminho oficial: uma execução completa

```bash
make run MACHINE=C1
```

Equivalente explícito, útil quando o binário ou o modelo não estão no caminho
padrão:

```bash
jevbench run-all --machine C1 --binary ./bin/jev --model-dir ./model
```

O `run-all` faz, em sequência:

1. coleta os metadados da máquina;
2. executa E1 (compatibilidade);
3. executa E2 (latência e vazão);
4. executa E3 (memória);
5. executa E4 (precisão e quantização);
6. valida cada JSON contra o schema;
7. grava `run.log` com o que aconteceu.

O resultado fica em:

```text
results/C1/<RUN_ID>/
├── machine.json
├── e1_compat.json
├── e2_latency.json
├── e3_memory.json
├── e4_accuracy.json
└── run.log
```

Se um experimento falhar, o erro é registrado no `run.log`, a execução é
interrompida e os JSON já gravados são preservados. Uma falha no E1 é um
resultado válido: ela indica que a máquina não atende aos requisitos.

### Passo a passo (diagnóstico)

Os comandos abaixo existem para investigar um experimento isolado:

```bash
jevbench e1 --machine C1
jevbench e2 --machine C1
jevbench e3 --machine C1
jevbench e4 --machine C1
```

Atenção: cada comando cria uma **execução própria**, com um `RUN_ID` diferente.
Use esse caminho apenas para diagnóstico. Para um conjunto completo e
comparável, use `run-all`.

### Validar os dados

```bash
make validate
```

Saída esperada:

```text
N arquivo(s) válido(s), 0 erro(s)
```

A validação confere `machine.json`, os quatro `e*.json` e `summary.json` contra
os schemas em `schemas/`.

### Gerar o relatório da execução e a comparação

```bash
make report-all MACHINE=C1
```

Isso gera:

- `results/C1/<RUN_ID>/report.md`: relatório legível da execução;
- `results/C1/<RUN_ID>/summary.json`: métricas-chave com IDs estáveis;
- `reports/machines/C1.md`: consolidado da máquina, com histórico;
- `reports/comparacao.md`: comparação entre todas as máquinas.

O relatório é derivado do JSON. Não edite `report.md` à mão: observações vão em
`results/C1/<RUN_ID>/notes.md` e são incorporadas na próxima geração.

Para verificar se o relatório commitado está atualizado:

```bash
jevbench report --machine C1 --check
```

### Gerar tabelas e figuras para o artigo

```bash
make analyze
```

Isso produz:

- `reports/tables/all_runs.csv` (formato longo);
- `reports/tables/viability.csv`;
- tabelas `hardware`, `latency`, `memory`, `accuracy` e `viability` em CSV e
  LaTeX;
- figuras em tons de cinza em `reports/figures/`.

### Repetir entre dias

A coleta pode variar entre sessões. Para estimar essa variação, repita o
protocolo completo em outro dia. Cada execução recebe um `RUN_ID` novo e entra
no histórico da máquina.

## Parâmetros padrão

| Parâmetro | Valor | Observação |
| --- | --- | --- |
| Aquecimento | 3 requisições descartadas | por cenário |
| Repetições medidas | 30 | por cenário |
| Pausa entre cenários | 20 s | reduz efeito térmico |
| Semente | 42 | ordem dos cenários e rodízio de textos |
| Threads | 2, 4, 8 e todas | valores acima dos núcleos lógicos são omitidos |
| Perguntas por requisição | 1 e 3 | espelha o fabricante |
| Timeout por requisição | 30 s | falha registrada se estourar |
| Vazão | 60 s sequenciais | por cenário |

Tempo estimado em uma máquina típica:

| Experimento | Tempo aproximado |
| --- | --- |
| E1 | ~2 min |
| E2 | 30–60 min (domina o tempo) |
| E3 | ~2 min |
| E4 | 5–10 min |
| **Total** | **~45–75 min** |

Os tempos são estimativas; dependem da CPU, do número de threads, do modelo e
da variante.

## Onde ficam os resultados e como compartilhar

| Arquivo | Conteúdo |
| --- | --- |
| `machine.json` | hardware, software, energia e notas da máquina |
| `e1_compat.json` | rodou ou não, estágio da falha, RSS ocioso |
| `e2_latency.json` | cenários, amostras brutas, p50/p95, vazão |
| `e3_memory.json` | fases de memória e pico |
| `e4_accuracy.json` | predições, acurácia, paridade, McNemar |
| `run.log` | log da execução |
| `report.md` | relatório legível |
| `summary.json` | métricas comparáveis |
| `notes.md` | observações do operador |

Para compartilhar uma máquina, abra um PR com a pasta
`results/<MÁQUINA>/<RUN_ID>/` completa. Inclua `report.md`, `summary.json` e
`notes.md`.

**Não commite:** binário do Jev, pasta `model/`, arquivos `.gguf`, `.zip`,
ambientes virtuais, chaves de API, dados pessoais ou hostname.

## Como comparar máquinas

O `summary.json` usa IDs estáveis, iguais em todas as máquinas, como
`lat.t4_short_q1_distinct.p50_ms`, `mem.peak_mb` e `acc.gguf_q8_0.accuracy`.
Isso permite montar a tabela `métrica × máquina` sem depender do texto do
relatório.

- Para leitura rápida: `reports/machines/<MÁQUINA>.md` e `reports/comparacao.md`.
- Para análise: `reports/tables/all_runs.csv`.
- Para o detalhe dos IDs: `docs/relatorios.md`.

## Checklist antes de rodar

- [ ] Notebook na tomada.
- [ ] Plano de energia em alto desempenho; no Linux, governor `performance`.
- [ ] Navegador, IDE, mensageiros e sincronização em nuvem fechados.
- [ ] Notificações e atualizações automáticas desativadas.
- [ ] Ambiente ventilado e 5 min de repouso antes do início.
- [ ] Temperatura ambiente aproximada anotada.
- [ ] `setup/VERSIONS.md` e `setup/checksums.txt` conferidos.
- [ ] Porta 8017 livre.
- [ ] `jevbench sysinfo --machine <ID>` revisado.

O roteiro completo está em `docs/protocolo.md`.

## Problemas comuns

| Sintoma | Causa provável | Ação |
| --- | --- | --- |
| `jev: command not found` | binário fora do `PATH` | `export PATH="$PWD/bin:$PATH"` ou use `--binary ./bin/jev` |
| `checksum não confere` | hash placeholder em `setup/checksums.txt` | preencher o SHA-256 real ou remover a linha |
| `server did not become healthy` | modelo no lugar errado, porta ocupada, binário incompatível | conferir `--model-dir`, liberar a porta e rodar `./bin/jev --help` |
| `prerequisites not met` | sem AVX2/Apple silicon ou pouca RAM livre | usar outra máquina ou liberar memória |
| `address already in use` | outro processo na porta 8017 | encerrar o processo (ou usar `--port` nos comandos de experimento isolados) |
| `refusing to overwrite existing result` | tentativa de reutilizar uma pasta de execução | usar um `RUN_ID` novo; nunca sobrescrever dados |
| latência muito variável | aquecimento térmico | pausar, ventilar e registrar em `notes.md` |
| hash do modelo diferente do esperado | versão do modelo mudou | abortar a coleta e registrar em `docs/divergencias.md` |

## Limitações e status atual

Limitações conhecidas:

- O Jev lê apenas inglês.
- O Jev não gera texto; a avaliação é de decisões e probabilidades.
- Os scores de pontuação estão em estágio inicial.
- O conjunto de perguntas é pequeno e escolhido pela equipe.
- Poucas máquinas participam da comparação.
- Resultados do fabricante foram medidos em uma única máquina e não são dados
  deste trabalho.

Status do repositório:

- E1–E4, CLI, relatórios, comparação e análise: implementados.
- Coleta real: C2 coletada em 2026-11-28
  (`results/C2/20261128-212916/`); C1 ainda pendente.
- `setup/VERSIONS.md` e `setup/checksums.txt`: preenchidos para o release
  `jevos-v5`.
- Dataset: lote semente de 8 perguntas; expansão para ~100, dupla rotulagem e
  kappa estão pendentes.
- Seleção da variante de quantização: resolvida para OpenVINO; paridade com
  GGUF continua pendente (veja `docs/divergencias.md`).

## Documentação

- `docs/protocolo.md`: roteiro operacional da coleta.
- `docs/metodologia.md`: desenho experimental e ameaças à validade.
- `docs/teoria.md`: inferência de LLM, quantização e métricas.
- `docs/relatorios.md`: formato do relatório e IDs de métrica.
- `docs/maquinas.md`: tabela de máquinas.
- `docs/divergencias.md`: itens a confirmar no README oficial do Jev.
- `data/README.md`: origem, processo e licença dos dados.

## Como citar

Veja `CITATION.cff`. Para a versão anônima de revisão, remova o arquivo e os
nomes dos autores antes de publicar o repositório.

## Licença

Código sob MIT; dados de `data/` sob CC-BY-4.0.
