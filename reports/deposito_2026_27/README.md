# Depósito das previsões de dengue 2026/27

Teste prospectivo do primeiro artigo do Pattern Blue (protocolo congelado `docs/protocolo_congelado_2026-11-15.md`, seção 8 e emenda E8).

- **Corte:** dados até a EW25/2026 (21 de junho de 2026), com os hashes de `reports/manifesto_artefatos_2026-11-15.sha256`. Nenhum dado da temporada 2026/27 foi usado.
- **Temporada prevista:** EW41/2026 a EW40/2027 (domingos de 11/10/2026 a 03/10/2027).
- **Unidades:** as 26 UFs do desafio (sem o ES) e as 15 cidades da trilha municipal.
- **Pontuação:** depois da EW40/2027, com a métrica primária do protocolo (WIS relativo ao B3 nas UFs) e as secundárias. Os arquivos não podem mudar depois do commit com a tag; o `MANIFEST.sha256` permite conferir.

## Arquivos

Um CSV por modelo e nível (`<modelo>_<state|city>.csv`), com as colunas `unit`, `date`, `pred` (mediana) e `lower_k`/`upper_k` dos intervalos centrais de 50%, 80%, 90% e 95%. `index.csv` lista cada arquivo com o rho usado na agregação para UF. `MANIFEST.sha256` tem o SHA-256 de todos (`sha256sum -c MANIFEST.sha256`).

| Modelo | O que é |
|---|---|
| B1 | Persistência das últimas 52 semanas, com erro multiplicativo empírico |
| B2 | Climatologia de casos por semana da temporada |
| B3 | Climatologia dos parâmetros de Richards (referência da métrica primária) |
| C1 | TFT v3, média de quantis das sementes 1, 2, 3, 4 e 42 treinadas no HPC |
| **C2** | **Média de quantis de B2, B3 e C1 (candidato escolhido, emenda E4)** |
| C3 | Total do C1 com a forma do B3 |
| C4 | Gradient boosting do log do total, com a forma do B3 |
| C5 | Chronos-Bolt Small, zero-shot |
| tft_v3_s* | Cada semente do C1, para medir o desvio entre sementes |
| tft_v3 | O modelo `final` anterior ao protocolo (semente 42, RTX 3050), como sensibilidade ao hardware; não é candidato |

## Reprodução

A partir de `src/`: `python deposito_2026_27.py locais`, depois o treino das tags de `hpc/tags_final_v3.txt` no HPC (`hpc/slurm_sementes.sh`), `python deposito_2026_27.py tft` e `python deposito_2026_27.py exportar`. O rho de cada modelo no corte de 2026 vem de `reports/v3/rho_by_cut.csv`, escolhido só com os cortes até 2024.
