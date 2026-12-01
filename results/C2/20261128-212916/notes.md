# Observações da coleta — C2

- Início do `run-all`: 2026-11-28T21:29:16Z (18:29 local).
- Máquina: Intel Core i5-8265U, 4 núcleos físicos / 8 lógicos, 15,5 GB RAM,
  AVX2 presente. SO: Omarchy (Arch), kernel 7.2.15.
- Notebook conectado à tomada e carregando (64% no início).
- Perfil de energia: `powerprofilesctl` em `performance`;
  `energy_performance_preference=performance`;
  `platform_profile=performance`; `intel_pstate=active`; turbo habilitado.
- O governor nominal permaneceu `powersave` em todos os núcleos; com
  `intel_pstate` ativo o perfil é aplicado via EPP/HWP, não pelo governor.
  Registrado como desvio nominal do checklist.
- Temperatura ambiente não foi medida.
- Aplicativos em segundo plano não foram fechados por controle do agente;
  load average ~0,8–1,2 antes do início.
- Versão fixada: jevos-v5, modelo OpenVINO INT8, fingerprint
  `d6c9958f24d8c5aa698625ae743cf93fadb22eba84ef7dde7580b7558e8bc94b`.
- E4 mede apenas `openvino_int8`; não há modelo GGUF executável pelo binário
  do Jev. A paridade entre quantizações fica pendente e registrada em
  `docs/divergencias.md`.
- Smoke test anterior (E1 isolado, 21:29Z): status ok, startup 3,9 s,
  RSS ocioso 1082 MB, uma requisição real com P(sim)=0,8484 em ~440 ms.
- Fim do `run-all`: 2026-11-28T21:57:24Z. Duração total: 28 min 8 s
  (E1 4,1 s; E2 27 min 46 s; E3 7,4 s; E4 9,8 s).
- Condições mantidas até o fim: AC/carregando, perfil `performance`.
