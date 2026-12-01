# Divergências e itens a verificar

Registro de diferenças entre a documentação e o observado. Nenhum item abaixo
deve ser resolvido por suposição.

Verificação feita em 2026-11-28 contra o release `jevos-v5` e o código-fonte
oficial (`feder-cr/jev`), antes da coleta da máquina C2.

| Item | Situação | Ação |
| --- | --- | --- |
| Versão do modelo (jevos-v5 vs. jevos-v2) | **confirmada**: release `jevos-v5` | fixada em `setup/VERSIONS.md` |
| Formato exato de `questions` na API | **confirmado**: dicionário nomeado, tipo `noul`, campo `instructions` | tradução isolada em `build_question` |
| Seleção da variante de quantização | **confirmada**: o binário só executa OpenVINO; GGUF é para llama.cpp, em pastas por variante | `--variants`/`--reference` no CLI; E4 mede só `openvino_int8` |
| Limpeza do cache de textos | **confirmada**: `--state-cache` (padrão 16 estados); reiniciar o servidor limpa | E2 compara `distinct` e `repeat` |
| RAM mínima exigida | **confirmada na documentação**: ~1 GB, ~1,4 GB com cache cheio | medir no E1/E3 |
| Tempo interno exposto na resposta | **parcial**: `/health` traz `model_files`, `fingerprint` e `engine`; a resposta traz `usage.input_tokens`; há header `Server-Timing` | usado `fingerprint` como hash do modelo |
| Paridade entre quantizações (E4) | **pendente**: não há modelo GGUF executável pelo binário do Jev | registrar como limitação; exigiria llama.cpp + adaptador |
| Nome e formato dos assets do release | **confirmado**: `jev-linux-x64.tar.gz` (tar.gz), não `.zip` | `setup/install_jev.sh` aceita tar.gz e zip |
