# Plano do segundo modelo: dados ampliados e grafo entre municípios

Rascunho de 2026-12-01. Não é protocolo: nada aqui foi treinado nem congelado. O protocolo do segundo modelo será escrito a partir deste plano e congelado antes de qualquer treino.

Em 2026-12-01 foi decidido ampliar os dados além do IMDC 2026, com bases espaciais, de satélite, de população, de educação e afins. A regra anterior, "os mesmos dados do IMDC", deixa de valer para o segundo modelo.

## Ponto de partida

O primeiro artigo mostra que, uma temporada à frente, o TFT sozinho empata com a climatologia de parâmetros: o C1 tem WIS relativo de 0,995 contra o B3. O ganho vem do ensemble C2 = B2 + B3 + C1, com WIS relativo de 0,939.

O TFT trata cada município como uma série isolada. O que ele sabe de cada lugar vem de:
- categorias estáticas: UF, Köppen, bioma, macrorregião e regional de saúde;
- séries semanais de clima, ENSO, IOD e PDO, chikungunya e acessos Afya.

Ele não recebe nenhum dado sobre a população, a urbanização, o saneamento ou os vizinhos de cada município.

**Duas perguntas:**
1. Dados sobre o lugar (população, ambiente, condições de vida) melhoram a previsão da temporada seguinte?
2. Saber o que acontece nos municípios vizinhos melhora essa previsão?

As duas hipóteses ficam separadas no desenho (ver Variantes). Sem essa separação, um ganho não poderia ser atribuído a nenhuma delas.

## Restrições que continuam valendo

- **Mesma formulação do v3:**
  - descritores da temporada por município: log do total, alpha, beta e semana do pico;
  - curva de Richards;
  - agregação para UF pela cópula com rho.
- **Mesma avaliação:**
  - os 10 cortes com origem móvel;
  - métrica primária: WIS relativo ao B3 nas 26 UFs, como média geométrica;
  - as métricas secundárias do protocolo congelado.
- **Sem vazamento:** cada dado entra em cada corte só na versão que estava publicada até a EW25 daquele ano (ver Regra de disponibilidade).
- **Regras do HPC:** treino só via `sbatch`, um job por vez, `--time` de no máximo 24 h, sem `--mem` nem `-c`. Nada pesado no hpchead, o que vale também para processar rasters.

## Dados novos

Todas as fontes abaixo são **candidatas, a verificar**. Antes de entrar no protocolo, cada uma precisa ter conferidos:
- a licença;
- a cobertura dos 5.570 municípios;
- os anos disponíveis;
- a data em que cada versão foi publicada.

| Grupo | Variáveis | Fontes candidatas | Resolução no tempo |
|---|---|---|---|
| **População** | densidade, % urbana, moradores por domicílio, estrutura etária, crescimento | IBGE: Censos 2010 e 2022, estimativas anuais (a população anual já está nos dados do IMDC) | censo e anual |
| **Educação e renda** | escolaridade, analfabetismo, IDHM, PIB per capita, % no CadÚnico ou Bolsa Família | Atlas Brasil (IDHM 2010), INEP, IBGE (PIB dos municípios), MDS | censo e anual |
| **Saneamento e moradia** | água encanada, coleta de lixo, esgoto, armazenamento de água | SNIS, Censo 2022 | anual, com defasagem |
| **Saúde** | cobertura da atenção básica, agentes comunitários e de endemias, unidades de saúde, vacinação contra a dengue (de 2024 em diante) | CNES, e-Gestor AB, SI-PNI | mensal e anual |
| **Satélite e terreno** | área urbana e uso do solo, NDVI, temperatura da superfície, luz noturna, altitude, água superficial | MapBiomas, MODIS (MOD13 e MOD11), VIIRS, Copernicus DEM ou SRTM, GHSL | anual e mensal |
| **Mobilidade, para o grafo** | ligações entre cidades, deslocamento para trabalho e estudo, voos | IBGE: REGIC 2018, ligações rodoviárias e hidroviárias, Censo (deslocamento pendular); ANAC | estático |
| **Outras arboviroses** | zika semanal | SINAN | semanal |

**Processamento:**
- Os rasters de satélite são agregados por município uma única vez, como média ponderada pela área urbana quando fizer sentido.
- Isso pode ser feito no Google Earth Engine ou com download e processamento em um nó de computação. **Nunca no hpchead.**
- O resultado é uma tabela `geocode × ano` (ou `× mês`) em `data/processed/`, com hash registrado.

### Regra de disponibilidade

Em cada corte (EW25 do ano t), cada variável usa a última versão publicada até essa data:
- **Censos:** o 2010 vale até a publicação dos resultados de 2022, que saíram em etapas a partir de 2023. A data de cada tema precisa ser conferida.
- **Séries anuais com defasagem de publicação,** como SNIS e PIB municipal: usar o ano t−2 ou a defasagem real de cada fonte.
- **Séries mensais de satélite:** só até maio do ano t.

A tabela de disponibilidade (fonte, versão, data de publicação, primeiro corte em que entra) faz parte do protocolo.

## O grafo

O arquivo `data/processed/adjacencia_edges.csv` atual não serve:
- tem 4.870 arestas e cobre só **2.729 dos 5.570 municípios**;
- só 4% das arestas cruzam fronteiras entre UFs;
- os `graph_embeddings.csv` foram calculados sobre ele e nunca entraram em nenhum modelo.

O grafo novo tem até quatro camadas de arestas:

1. **Contiguidade *queen*,** calculada do `shape_muni.gpkg` (5.570 polígonos, SIRGAS 2000), incluindo as fronteiras entre UFs.
2. **Hierarquia de saúde:** município → regional → macrorregional → UF, conforme `map_regional_health.csv`. Isso também conecta as ilhas.
3. **Mobilidade:** arestas com peso dadas pela REGIC, pelas ligações rodoviárias e pelo deslocamento pendular, se as fontes forem confirmadas.
4. **Atributos topológicos de cada nó:**
   - grau;
   - centralidade de autovetor;
   - PageRank;
   - coeficiente de agrupamento;
   - um *embedding* espectral de 16 dimensões.

   São calculados sobre as camadas 1 a 3.

**Verificações antes de usar:**
- o grafo deve ter uma única componente conexa;
- distribuição do grau;
- mapa de conferência em algumas UFs.

## Variantes

Com dados novos e grafo ao mesmo tempo, o desenho é fatorial. O número de variantes fica limitado e elas são registradas antes do treino. Os 10 cortes já foram usados para escolher o C2, então cada variante a mais aumenta o risco de escolher por acaso.

| | Sem vizinhos | Com vizinhos |
|---|---|---|
| **Dados do IMDC** | C1 (já existe) | **G0:** TFT + defasagens espaciais e atributos do grafo |
| **Dados ampliados** | **D0:** TFT + dados novos | **DG:** rede de grafo espaço-temporal com os dados novos |

- **D0** isola o efeito dos dados novos e **G0** isola o efeito da vizinhança, ambos com o TFT do v3.
- As defasagens espaciais de G0 são a log-incidência semanal dos vizinhos e da regional, com média ponderada pela população, mais o total da temporada anterior nos vizinhos.
- **DG** é o modelo novo:
  - cada município passa por um codificador temporal (GRU ou TCN) das 52 semanas e das covariáveis semanais;
  - as covariáveis estáticas e anuais entram como atributos do nó;
  - depois vêm 2 camadas de passagem de mensagens (GraphSAGE ou GAT) e as cabeças de quantis para os 4 descritores, com a mesma perda e a mesma máscara do v3.
- **Ensemble:** média de quantis de B2, B3 e a melhor das três variantes, escolhida só com os cortes até 2024, como no rho. É o análogo do C2.
- **Grupos de variáveis definidos antes do treino.** Não há seleção de variáveis nos cortes de avaliação. A importância de cada grupo é medida depois, por permutação, e entra só como descrição.

**Treino:**
- 5 sementes por variante, como o C1;
- teto de 100 épocas, com paciência 10;
- as curvas são registradas para mostrar se o treino terminou por parada antecipada ou por limite;
- o treino em duas etapas do v3 se mantém.

Para DG, o grafo inteiro cabe na memória, com 5.570 nós; cada passo de treino processa uma temporada completa.

## Avaliação e o que conta como resultado

- **Comparações principais:**
  - o ensemble novo contra o C2, a pergunta do artigo;
  - D0, G0 e DG contra C1, o efeito de cada componente.

  Todas usam o WIS relativo com intervalo por *bootstrap* entre os cortes.
- **Ablações obrigatórias em DG:**
  - o grafo trocado por um aleatório com o mesmo grau;
  - as variáveis novas embaralhadas entre municípios.

  Se o resultado não piorar, o ganho não vem do que se supõe.
- **Diagnóstico do pico:** o erro na semana do pico por UF.
- **Comparabilidade:** com dados de fora do desafio, a comparação com as equipes do IMDC deixa de ser justa. Ela sai do artigo ou fica só como contexto.
- **Teste prospectivo:** a temporada 2026/27 já começou (EW41/2026). O teste limpo é **2027/28**: as previsões precisam ser depositadas com hash antes da EW41/2027, em outubro de 2027. Para isso, todos os dados novos precisam estar disponíveis até a EW25/2027.

## Etapas

1. **Levantamento das fontes:** para cada uma, licença, cobertura, anos e datas de publicação. O resultado é a tabela de disponibilidade.
2. **Download e montagem** das tabelas `geocode × ano` e `× mês`, com hash. Os rasters vão para o GEE ou para um nó de computação.
3. **Grafo:** `src/grafo_v2.py`, com as camadas, os atributos e as verificações.
4. **Pré-processamento:** junção com a base v3 e checagem de vazamento por corte.
5. **Protocolo:** `docs/protocolo_modelo2.md`, com as variantes, os grupos de variáveis, os hiperparâmetros, as métricas e as ablações. Commit e tag **antes** do primeiro `sbatch`.
6. **Treino de D0 e G0** no HPC, com os 10 cortes e 5 sementes, um job por vez.
7. **Implementação de DG:** teste local com um corte e poucas épocas, depois o treino no HPC.
8. **Avaliação, ensemble e ablações.**
9. **Depósito 2027/28** antes da EW41/2027, e pontuação depois da EW40/2028.

## Decisões pendentes

- **Prioridade das fontes:** levantar todas ou começar por um núcleo (Censo, saneamento, MapBiomas e mobilidade do IBGE) e acrescentar o resto depois. Cada fonte custa download e montagem.
- **Satélite:** processar no Google Earth Engine, o que exige uma conta sua, ou baixar os rasters, o que gera tráfego e processamento local ou no HPC.
- **Biblioteca da rede de grafo:** PyTorch Geometric ou uma implementação própria com matriz esparsa. A própria é simples para 5.570 nós e evita uma dependência nova.
- **Topologia além de atributos de nó:** por exemplo, curvas de Euler da incidência sobre o grafo. A sugestão é deixar como análise exploratória, fora das variantes.
