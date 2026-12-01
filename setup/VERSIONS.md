# Versões fixadas

Nenhum experimento é válido sem esta tabela preenchida. Preencha os campos com
os valores do release usado e congele-os até o fim da coleta.

| Item | Valor | Observação |
| --- | --- | --- |
| Versão do binário | jevos-v5 | tag do release do Jev |
| Arquivo Linux | jev-linux-x64.tar.gz | asset `.tar.gz` |
| Arquivo Windows | jev-windows-x64.zip | asset `.zip` |
| SHA-256 do zip do modelo | 0a1159c31b9c2abc484af9c866cdcfe5279fdf592b368636625c5a795f970acc | `jevos-v5-openvino-int8.zip` |
| Fingerprint do modelo (/health) | d6c9958f24d8c5aa698625ae743cf93fadb22eba84ef7dde7580b7558e8bc94b | campo `fingerprint` |
| Versão do OpenVINO | 2026.4.0 (2026.4.0-22959-99c81491cc3-releases/2026/4) | campo `engine` do `/health` |
| Data de congelamento | 2026-11-28 | data da coleta de referência |

Os hashes de download estão em `setup/checksums.txt`, copiados do
`SHA256SUMS.txt` publicado no release.

## Procedimento

1. Baixar o release e calcular o SHA-256 com `sha256sum` ou `Get-FileHash`.
2. Registrar o hash em `setup/checksums.txt`.
3. Subir o servidor e comparar o hash do modelo informado por `/health`.
4. Se o hash divergir, abortar a coleta e registrar em `docs/divergencias.md`.
