<!-- GERADO AUTOMATICAMENTE por jevbench report. Não editar. -->

# C2 — Intel(R) Core(TM) i5-8265U CPU @ 1.60GHz · 15.5 GB · Linux

**Veredito:** ⚠️ inconclusivo — faltam dados

**Números-chave:** p95 352.6 ms · 8.1 req/s · pico 1298 MB (8.19% da RAM)

## Ficha da coleta

| Campo | Valor |
|---|---|
| run_id | 20261128-212916 |
| início → fim (UTC) | 2026-11-28T21:29:17.059111Z → 2026-11-28T21:57:24.680082Z |
| variante | openvino_int8 |
| modelo (fingerprint) | d6c9958f24d8 |
| seed | 42 |
| status | ok |

## 1. Máquina

| Item | Valor |
|---|---|
| CPU | Intel(R) Core(TM) i5-8265U CPU @ 1.60GHz |
| Núcleos físicos / lógicos | 4 / 8 |
| Flags relevantes | fpu, vme, de, pse, tsc, msr, pae, mce |
| AVX2 | sim |
| Apple silicon | não |
| RAM | 15.5 GB |
| SO | Linux 7.2.15-1-omarchy |
| Distribuição | Omarchy |
| Energia | ac |
| Governor / plano | powersave |

## 2. E1 — Compatibilidade

| Campo | Valor |
|---|---|
| Status | ok |
| Estágio da falha | — |
| Erro | — |
| Inicialização | 3.902 s |
| RSS ocioso | 1083.1 MB |
| Modelo (/health) | d6c9958f24d8 |

## 3. E2 — Latência e vazão

### 3.1 Resumo por cenário

| Cenário | n | p50 (ms) | IC95 p50 | p95 (ms) | CV | req/s |
|---|---|---|---|---|---|---|
| t2_long_q1_distinct | 30 | 193.18 | [191.62, 193.68] | 194.72 | 0.011 | 4.93 |
| t2_long_q1_repeat | 30 | 187.64 | [187.13, 188.79] | 189.93 | 0.010 | 5.05 |
| t2_long_q3_distinct | 30 | 344.17 | [342.20, 344.69] | 348.23 | 0.009 | 2.80 |
| t2_short_q1_distinct | 30 | 184.93 | [184.40, 186.18] | 189.71 | 0.011 | 5.15 |
| t2_short_q1_repeat | 30 | 185.34 | [183.81, 185.78] | 186.53 | 0.012 | 5.17 |
| t2_short_q3_distinct | 30 | 346.52 | [344.95, 350.03] | 352.58 | 0.013 | 2.78 |
| t4_long_q1_distinct | 30 | 114.77 | [113.57, 116.46] | 119.53 | 0.058 | 7.75 |
| t4_long_q1_repeat | 30 | 127.34 | [123.94, 136.02] | 343.02 | 0.474 | 7.70 |
| t4_long_q3_distinct | 30 | 217.55 | [215.36, 219.60] | 279.94 | 0.098 | 4.23 |
| t4_short_q1_distinct | 30 | 109.96 | [109.37, 110.59] | 117.04 | 0.023 | 8.13 |
| t4_short_q1_repeat | 30 | 110.74 | [110.00, 111.62] | 113.60 | 0.046 | 8.10 |
| t4_short_q3_distinct | 30 | 208.82 | [204.56, 210.52] | 229.10 | 0.050 | 4.35 |
| t8_long_q1_distinct | 30 | 115.91 | [115.27, 116.66] | 132.35 | 0.043 | 7.82 |
| t8_long_q1_repeat | 30 | 114.92 | [114.48, 115.64] | 127.38 | 0.066 | 7.87 |
| t8_long_q3_distinct | 30 | 218.17 | [215.78, 219.52] | 223.82 | 0.027 | 4.20 |
| t8_short_q1_distinct | 30 | 103.24 | [102.69, 103.79] | 126.46 | 0.059 | 8.03 |
| t8_short_q1_repeat | 30 | 109.56 | [108.52, 110.62] | 127.30 | 0.055 | 8.10 |
| t8_short_q3_distinct | 30 | 188.69 | [186.04, 191.92] | 207.93 | 0.041 | 4.37 |

### 3.2 Leitura dos fatores

- Menor p50: 103.24 ms; maior p95: 352.58 ms.
- Texto repetido muda o p50 em -0.41 ms (-0.2%).

### 3.3 Gráfico

```mermaid
xychart-beta
    title "p50 por threads — texto short, 1 pergunta(s)"
    x-axis ["2", "4", "8"]
    y-axis "ms" 0 --> 213
    line [184.9, 110.0, 103.2]
```

## 4. E3 — Memória

| Fase | RSS (MB) | Referência (MB) | Delta (MB) | % da RAM |
|---|---|---|---|---|
| idle | 1083.0 | 1000.0 | 83.0 | 6.83 |
| first_long_request | 1278.4 | n/d | n/d | 8.06 |
| cache_full | 1298.2 | 1400.0 | -101.8 | 8.19 |
| peak | 1298.2 | n/d | n/d | 8.19 |

RAM livre: 9.8 GB antes, 9.8 GB depois.

## 5. E4 — Precisão e quantização

> A acurácia não depende do hardware; esta seção também verifica o determinismo.

### 5.1 Acurácia por variante

| Variante | n | Acurácia | IC95 Wilson | stated_fact | computation |
|---|---|---|---|---|---|
| openvino_int8 | 8 | 0.875 | [0.529, 0.978] | 1.000 | 0.750 |

### 5.2 Comparações

_Nenhuma comparação: apenas uma variante de quantização foi medida._

Determinismo: não verificado.

## 6. Viabilidade

| Critério | Limiar | Valor | Situação |
|---|---|---|---|
| Compatibilidade | E1 ok | pass | ✅ |
| Latência | p95 < 500 ms | 352.58 ms | ✅ |
| Memória | pico < 50% da RAM | 8.19% | ✅ |
| Precisão | perda <= 2 p.p. | n/d p.p. | ⚠️ |

**Resultado geral:** ⚠️ unknown.

## Observações do operador

> # Observações da coleta — C2
> 
> - Início do `run-all`: 2026-11-28T21:29:16Z (18:29 local).
> - Máquina: Intel Core i5-8265U, 4 núcleos físicos / 8 lógicos, 15,5 GB RAM,
>   AVX2 presente. SO: Omarchy (Arch), kernel 7.2.15.
> - Notebook conectado à tomada e carregando (64% no início).
> - Perfil de energia: `powerprofilesctl` em `performance`;
>   `energy_performance_preference=performance`;
>   `platform_profile=performance`; `intel_pstate=active`; turbo habilitado.
> - O governor nominal permaneceu `powersave` em todos os núcleos; com
>   `intel_pstate` ativo o perfil é aplicado via EPP/HWP, não pelo governor.
>   Registrado como desvio nominal do checklist.
> - Temperatura ambiente não foi medida.
> - Aplicativos em segundo plano não foram fechados por controle do agente;
>   load average ~0,8–1,2 antes do início.
> - Versão fixada: jevos-v5, modelo OpenVINO INT8, fingerprint
>   `d6c9958f24d8c5aa698625ae743cf93fadb22eba84ef7dde7580b7558e8bc94b`.
> - E4 mede apenas `openvino_int8`; não há modelo GGUF executável pelo binário
>   do Jev. A paridade entre quantizações fica pendente e registrada em
>   `docs/divergencias.md`.
> - Smoke test anterior (E1 isolado, 21:29Z): status ok, startup 3,9 s,
>   RSS ocioso 1082 MB, uma requisição real com P(sim)=0,8484 em ~440 ms.
> - Fim do `run-all`: 2026-11-28T21:57:24Z. Duração total: 28 min 8 s
>   (E1 4,1 s; E2 27 min 46 s; E3 7,4 s; E4 9,8 s).
> - Condições mantidas até o fim: AC/carregando, perfil `performance`.

## Rastreabilidade

| Arquivo | sha256 | Bytes |
|---|---|---|
| machine.json | 5dabdb9a287c32da | 2489 |
| e1_compat.json | cac715f44b41b825 | 1819 |
| e2_latency.json | bb83f05147eb7777 | 21376 |
| e3_memory.json | dcbc95c026228247 | 1248 |
| e4_accuracy.json | 182f3ad550e0f20d | 2957 |
| notes.md | e43e3b14f7dfa2a6 | 1468 |
