> **Exemplo ilustrativo gerado de `tests/fixtures/run_C1`. Não são medições reais.**

<!-- GERADO AUTOMATICAMENTE por jevbench report. Não editar. -->

# C1 — Intel Core Ultra 7 255H · 32.0 GB · Linux

**Veredito:** ✅ viável — passa em todos os critérios com limiar

**Números-chave:** p95 145.3 ms · 52.9 req/s · pico 1412 MB (4.31% da RAM) · perda 0.0 p.p.

## Ficha da coleta

| Campo | Valor |
|---|---|
| run_id | 20261124-190000 |
| início → fim (UTC) | 2026-11-24T19:00:00Z → 2026-11-24T19:31:12Z |
| variante | openvino_int8 |
| modelo (fingerprint) | abc123 |
| seed | 42 |
| status | ok |

## 1. Máquina

| Item | Valor |
|---|---|
| CPU | Intel Core Ultra 7 255H |
| Núcleos físicos / lógicos | 16 / 16 |
| Flags relevantes | avx2, avx512f |
| AVX2 | sim |
| Apple silicon | não |
| RAM | 32.0 GB |
| SO | Linux 6.8.0 |
| Distribuição | Ubuntu 24.04 |
| Energia | ac |
| Governor / plano | performance |

## 2. E1 — Compatibilidade

| Campo | Valor |
|---|---|
| Status | ok |
| Estágio da falha | — |
| Erro | — |
| Inicialização | 1.842 s |
| RSS ocioso | 1010.0 MB |
| Modelo (/health) | abc123 |

## 3. E2 — Latência e vazão

### 3.1 Resumo por cenário

| Cenário | n | p50 (ms) | IC95 p50 | p95 (ms) | CV | req/s |
|---|---|---|---|---|---|---|
| t2_long_q1_distinct | 30 | 122.03 | [119.30, 125.19] | 128.81 | 0.040 | 15.00 |
| t2_short_q1_distinct | 30 | 47.30 | [46.28, 48.63] | 51.49 | 0.041 | 37.50 |
| t2_short_q1_repeat | 30 | 43.18 | [42.47, 43.67] | 45.90 | 0.036 | 41.86 |
| t2_short_q3_distinct | 30 | 52.73 | [51.28, 54.53] | 56.00 | 0.043 | 34.62 |
| t4_long_q1_distinct | 30 | 93.63 | [92.06, 95.13] | 101.99 | 0.038 | 18.75 |
| t4_long_q3_distinct | 30 | 136.85 | [132.98, 141.37] | 145.26 | 0.044 | 13.33 |
| t4_short_q1_distinct | 30 | 38.32 | [37.55, 38.98] | 40.38 | 0.036 | 47.37 |
| t4_short_q1_repeat | 30 | 34.62 | [34.30, 35.45] | 36.45 | 0.037 | 52.94 |
| t4_short_q3_distinct | 30 | 42.12 | [40.54, 43.07] | 44.03 | 0.042 | 43.90 |
| t8_short_q1_distinct | 30 | 35.66 | [35.03, 36.68] | 38.06 | 0.041 | 50.70 |

### 3.2 Leitura dos fatores

- Menor p50: 34.62 ms; maior p95: 145.26 ms.
- Texto repetido muda o p50 em 4.12 ms (8.7%).

### 3.3 Gráfico

```mermaid
xychart-beta
    title "p50 por threads — texto short, 1 pergunta(s)"
    x-axis ["2", "4", "8"]
    y-axis "ms" 0 --> 55
    line [47.3, 38.3, 35.7]
```

## 4. E3 — Memória

| Fase | RSS (MB) | Referência (MB) | Delta (MB) | % da RAM |
|---|---|---|---|---|
| idle | 1010.0 | 1000.0 | 10.0 | 3.08 |
| first_long_request | 1245.0 | n/d | n/d | 3.80 |
| cache_full | 1408.0 | 1400.0 | 8.0 | 4.30 |
| peak | 1412.0 | n/d | n/d | 4.31 |

RAM livre: 28.4 GB antes, 26.9 GB depois.

## 5. E4 — Precisão e quantização

> A acurácia não depende do hardware; esta seção também verifica o determinismo.

### 5.1 Acurácia por variante

| Variante | n | Acurácia | IC95 Wilson | stated_fact | computation |
|---|---|---|---|---|---|
| gguf_q8_0 | 12 | 0.500 | [0.254, 0.746] | 0.667 | 0.333 |
| gguf_q4_k_m | 12 | 0.500 | [0.254, 0.746] | 0.500 | 0.500 |
| openvino_int8 | 12 | 0.583 | [0.320, 0.807] | 0.833 | 0.333 |

### 5.2 Comparações

| A | B | Dif. média |P(sim)| | Perda (p.p.) | McNemar p |
|---|---|---|---|---|
| gguf_q8_0 | gguf_q4_k_m | 0.107 | 0.0 | 0.479 |
| gguf_q8_0 | openvino_int8 | 0.053 | -8.3 | 1.000 |

Determinismo: não verificado.

## 6. Viabilidade

| Critério | Limiar | Valor | Situação |
|---|---|---|---|
| Compatibilidade | E1 ok | pass | ✅ |
| Latência | p95 < 500 ms | 145.26 ms | ✅ |
| Memória | pico < 50% da RAM | 4.31% | ✅ |
| Precisão | perda <= 2 p.p. | 0.0 p.p. | ✅ |

**Resultado geral:** ✅ pass.

## Observações do operador

> Coleta feita na tomada, governador performance, sem aplicativos pesados.
> Temperatura ambiente aproximada: 24 C. Nenhum desvio do protocolo.

## Rastreabilidade

| Arquivo | sha256 | Bytes |
|---|---|---|
| machine.json | 473715c3689ac6d8 | 736 |
| e1_compat.json | 24e7753f7adff2a7 | 711 |
| e2_latency.json | d184f7b08dc8dd1e | 11379 |
| e3_memory.json | 48d05e847f5e0a2b | 1235 |
| e4_accuracy.json | e1761c827add7d23 | 9122 |
| notes.md | 50614b473b9700c2 | 140 |
