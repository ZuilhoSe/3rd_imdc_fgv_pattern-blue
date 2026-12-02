# Plano do segundo modelo: grafo entre municípios

Rascunho de 2026-12-01. Não é protocolo: nada aqui foi treinado nem congelado. O protocolo do segundo modelo será escrito a partir deste plano e congelado antes de qualquer treino.

## Ponto de partida

O primeiro artigo mostra que, uma temporada à frente, o TFT sozinho empata com a climatologia de parâmetros: o C1 tem WIS relativo de 0,995 contra o B3. O ganho vem do ensemble C2 = B2 + B3 + C1, com WIS relativo de 0,939.

O TFT trata cada município como uma série isolada. A informação espacial entra só por categorias estáticas: UF, Köppen, bioma, macrorregião e regional de saúde.

**Pergunta do segundo modelo:** saber o que acontece nos municípios vizinhos melhora a previsão da temporada seguinte?

A hipótese é que sim, em duas frentes:
- no total da temporada, porque a transmissão e a imunidade de rebanho são regionais;
- no momento do pico, porque as epidemias se espalham entre municípios próximos.

## Restrições que continuam valendo

- **Mesmos dados do IMDC 2026**, sem trocar a base (direção definida em 2026-11-05). O grafo é construído só com arquivos que vieram do desafio: `shape_muni.gpkg` e `map_regional_health.csv`. Dados de mobilidade, como o IBGE REGIC ou fluxos rodoviários, ficam de fora, a menos que se decida o contrário (ver Decisões).
- **Mesma formulação do v3:**
  - descritores da temporada por município: log do total, alpha, beta e semana do pico;
  - curva de Richards;
  - agregação para UF pela cópula com rho.

  Assim, a única diferença em relação ao C1 é o componente espacial, e a comparação mede o efeito dele.
- **Mesma avaliação:**
  - os 10 cortes com origem móvel;
  - métrica primária: WIS relativo ao B3 nas 26 UFs, como média geométrica;
  - as métricas secundárias do protocolo congelado.
- **Regras do HPC:** treino só via `sbatch`, um job por vez, `--time` de no máximo 24 h, sem `--mem` nem `-c`.

## O grafo

O arquivo `data/processed/adjacencia_edges.csv` atual não serve:
- tem 4.870 arestas e cobre só **2.729 dos 5.570 municípios**;
- só 4% das arestas cruzam fronteiras entre UFs;
- os `graph_embeddings.csv` foram calculados sobre ele e nunca entraram em nenhum modelo.

O grafo novo tem três camadas:

1. **Contiguidade *queen* entre municípios,** calculada do `shape_muni.gpkg` (5.570 polígonos, SIRGAS 2000). Inclui as fronteiras entre UFs.
2. **Hierarquia de saúde:** cada município se liga à sua regional, cada regional à sua macrorregional, e cada macrorregional à sua UF, conforme `map_regional_health.csv`. Isso também conecta os municípios sem vizinho por contiguidade, como as ilhas.
3. **Atributos topológicos estáticos de cada nó,** recalculados sobre o grafo novo:
   - grau;
   - centralidade de autovetor;
   - PageRank;
   - coeficiente de agrupamento;
   - um *embedding* espectral de 16 dimensões.

**Verificações antes de usar:**
- número de componentes conexas, que deve ser 1 depois da camada 2;
- distribuição do grau;
- mapa de conferência em algumas UFs.

## Variantes, em ordem crescente de custo

O número de variantes fica limitado a três e elas são registradas antes do treino. Os 10 cortes já foram usados para escolher o C2, então cada variante a mais aumenta o risco de escolher por acaso.

| Variante | O que muda | Por que |
|---|---|---|
| **G0: TFT + atributos espaciais** | O mesmo TFT do v3, com covariáveis novas:<br>• defasagens espaciais (média, ponderada pela população, da log-incidência semanal dos vizinhos de 1ª ordem e da regional);<br>• o total da temporada anterior nos vizinhos;<br>• os atributos topológicos como `static_reals`. | É a mudança mais barata. Se não ajudar, uma GNN dificilmente ajuda. |
| **G1: GNN espaço-temporal** | Cada município passa por um codificador temporal (GRU ou TCN) das últimas 52 semanas e das covariáveis climáticas. Depois vêm 2 camadas de passagem de mensagens (GraphSAGE ou GAT) no grafo das três camadas, e por fim cabeças de quantis para os 4 descritores, com a mesma perda e a mesma máscara do v3. | Os vizinhos passam a influenciar a previsão de forma aprendida, não por médias fixas. |
| **G2: ensemble** | Média de quantis de B2, B3 e a melhor entre G0 e G1. A escolha usa só os cortes até 2024, como no rho. | É o análogo do C2, e a comparação direta é contra o C2. |

**Treino:**
- G0 e G1 treinam com 5 sementes, como o C1;
- teto de épocas maior que o do v3 (100, com paciência 10);
- as curvas são registradas para mostrar se o treino terminou por parada antecipada ou por limite.

O treino em duas etapas do v3 se mantém.

Para G1, o grafo inteiro cabe na memória: são 5.570 nós. Cada passo de treino processa uma temporada completa de todos os municípios.

## Avaliação e o que conta como resultado

- **Comparações principais:**
  - G2 contra C2, a pergunta do artigo;
  - G0 e G1 contra C1, o efeito isolado do espaço.

  Todas usam o WIS relativo com intervalo por *bootstrap* entre os cortes, como no primeiro artigo.
- **Ablação obrigatória em G1:** o mesmo modelo com o grafo trocado por um aleatório com o mesmo grau. Se o resultado não piorar, o ganho não vem da vizinhança.
- **Diagnóstico do pico:** o erro na semana do pico por UF, já que é onde a hipótese espacial deveria aparecer.
- **Teste prospectivo:** a temporada 2026/27 já começou (EW41/2026). Uma previsão feita agora, mesmo usando dados só até EW25/2026, não é prospectiva no mesmo sentido do depósito. O teste limpo é **2027/28**: as previsões precisam ser depositadas com hash antes da EW41/2027, em outubro de 2027.

## Etapas

1. **Grafo:** um script `src/grafo_v2.py` que gera as arestas das três camadas e os atributos, com as verificações acima. Roda localmente.
2. **Atributos de G0:** defasagens espaciais em `preprocess`, com a mesma checagem de vazamento do v3 (nada posterior ao corte).
3. **Protocolo:** `docs/protocolo_modelo2.md`, com as variantes, os hiperparâmetros, as métricas e as ablações. Commit e tag **antes** do primeiro `sbatch`.
4. **Treino de G0** no HPC: 10 cortes × 5 sementes.
5. **Implementação e teste de G1** localmente, com um corte e poucas épocas, só para checar o código. Depois, o treino no HPC.
6. **Avaliação, G2 e ablação.**
7. **Depósito 2027/28** antes da EW41/2027, e pontuação depois da EW40/2028.

## Decisões pendentes

- **Mobilidade:** manter só contiguidade e hierarquia de saúde, como está previsto aqui, ou abrir uma exceção para dados de mobilidade de fora do desafio. A segunda opção muda a regra dos "mesmos dados do IMDC".
- **Biblioteca da GNN:** PyTorch Geometric, que não está instalado no ambiente local nem verificado no HPC, ou uma implementação própria com matriz esparsa. Para 5.570 nós e 2 camadas, a implementação própria é simples e evita uma dependência nova.
- **Topologia além de atributos de nó:** usar, por exemplo, curvas de Euler da incidência sobre o grafo como covariável. Isso ficaria como análise exploratória fora das três variantes, para não aumentar o número de comparações.
