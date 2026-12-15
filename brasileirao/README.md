# Futebol ML

Sistema para sincronizar partidas do Campeonato Brasileiro, gerar features historicas, treinar modelos de V/E/D e estimar gols para consumo no banco e no Power BI.

## Estrutura

- `api/`: cliente e servicos da API BSD Sports.
- `core/`: regras compartilhadas, nomes de times e calculos historicos.
- `data/`: planilhas usadas pelo ETL.
- `database/`: schemas PostgreSQL, conexao e carga do Data Warehouse.
- `docs/`: scripts SQL para os bancos e modelos conceituais.
- `etl/`: importacao de planilhas, sincronizacao da API e geracao de features.
- `interface/`: aplicacao Streamlit.
- `ml/`: dataset, treinamento e previsoes.
- `models/`: artefato treinado `best_model.pkl`.
- `scripts/`: scripts historicos de apoio.

## Requisitos

- Python 3.13 ou superior.
- PostgreSQL acessivel em `localhost:5433`.
- Bancos `futebol_ml` e `dw_futebol_ml` criados.
- Copie `.env.example` para `.env` e `config.py.example` para `config.py` nesta pasta. Preencha o token BSD e os dados locais de conexao:

```env
BSD_API_TOKEN=seu_token
ML_ENV=development
CURRENT_SEASON=2026
DB_HOST=localhost
DB_PORT=5433
DB_NAME=futebol_ml
DB_DW_NAME=dw_futebol_ml
DB_USER=seu_usuario
DB_PASSWORD=sua_senha
```

`config.py` e `.env` sao arquivos locais ignorados pelo Git. As configuracoes de liga e temporadas permanecem em `config.py`.

## Instalar

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Para criar os bancos, execute `docs/Banco Operacional/01_banco_operacional.sql` no banco operacional e, no banco `dw_futebol_ml`, execute `docs/DW/01_dw_schema.sql` seguido de `docs/DW/02_dw_procedure.sql`. Os scripts criam objetos ausentes sem apagar tabelas ou dados existentes. As versoes de origem ficam em `database/create.sql`, `database/dw_create.sql` e `database/dw_procedure.sql`.

## Executar a interface

Na raiz do projeto:

```powershell
streamlit run interface/app.py
```

A interface possui estas operacoes:

1. **Importar planilhas**: faz upsert das partidas e estatisticas de `data/`. Times e partidas existentes nao sao duplicados. A tela informa quantas partidas eram novas e quantas ja existiam.
2. **Sincronizar API**: consulta as partidas da temporada selecionada e processa aquelas cujos IDs ainda não existem em `partidas`. Também busca partidas existentes com placar incompleto; só corrige as que a API já marca como finalizadas e para as quais informa os dois gols. Nesses casos, preenche apenas os campos vazios do registro, sem sobrescrever valores já preenchidos. Partidas completas e partidas futuras ainda sem resultado são ignoradas. Ao final, recalcula as features e, em produção, treina novamente o modelo e atualiza as previsões dos jogos futuros da temporada selecionada. `data_previsao` indica a última atualização das probabilidades.
3. **Gerar Features**: recalcula as variaveis historicas e atualiza a tabela `features`.
4. **Treinar Modelo**: treina V/E/D e dois regressores auxiliares de gols, salvando `models/best_model.pkl`.
5. **Atualizar Previsoes**: calcula probabilidades V/E/D, gols previstos e o V/E/D derivado do placar, fazendo upsert em `previsoes`.

Ordem recomendada para carga inicial:

1. Importar planilhas.
2. Gerar Features.
3. Treinar Modelo.
4. Atualizar Previsoes.

Para dados novos da API:

1. Selecione a temporada.
2. Clique em Sincronizar API.
3. Clique em Gerar Features.
4. Clique em Atualizar Previsoes.

## Ambientes e assertividade

O ambiente e controlado por `ML_ENV` no `.env`. Com `ML_ENV=development`, o treinamento e a avaliacao continuam usando 2025, para desenvolvimento reproduzivel. Com `ML_ENV=production`, o sistema usa `CURRENT_SEASON` (por padrao o ano atual), le os jogos concluídos do banco, recalcula as features, treina novamente, prevê somente os jogos futuros e grava a assertividade acumulada em `metricas_modelo`.

No fluxo de produção, as previsões antigas não são sobrescritas antes da avaliação. A assertividade só considera previsões registradas antes do início da partida e conta confrontos duplicados uma vez. Previsões históricas geradas depois das partidas não entram nessa métrica de desempenho ao vivo.

Para produção:

```env
ML_ENV=production
CURRENT_SEASON=2026
```

Para comparar períodos de treino e classificadores com validação temporal:

```powershell
python -m ml.model_selection
```

O teste usa as temporadas disponíveis de 2023 em diante e só treina cada
temporada de validação com temporadas anteriores. A comparação informa a
assertividade anual dos cinco classificadores, a janela de treino, a
assertividade balanceada e um baseline simples que sempre prevê a classe mais
frequente no treino. A média usada para escolher o modelo considera apenas
temporadas completas anteriores; a temporada atual pode aparecer no relatório,
mas não influencia a seleção. Cópias da mesma rodada, mandante e visitante,
registradas com até um dia de diferença, são removidas antes do cálculo das
features e contadas uma única vez. O relatório detalhado fica em
`models/training_window_comparison.csv`.

Em produção, clicar em **Treinar Modelo** executa novamente essa validação,
escolhe automaticamente a combinação com maior assertividade média nas
temporadas completas e retreina os modelos na janela escolhida. A tabela anual
e a decisão ficam visíveis na interface. `TRAIN_START_YEAR` e
`BEST_PRODUCTION_MODEL` em `config.py` permanecem como fallback para o
backfill walk-forward, que não pode selecionar usando temporadas futuras. A
sincronização da API reutiliza a janela e o modelo da última seleção para evitar
repetir o benchmark completo a cada sincronização.

A tabela `metricas_modelo` e a área **Métricas para o BI** da interface mostram a assertividade V/E/D, a assertividade derivada dos gols e os erros médios de gols.

## Tabelas principais

- `times`: cadastro dos times.
- `partidas`: calendario, mandante, visitante e gols reais quando disponiveis.
- `estatisticas_partida`: estatisticas coletadas da API ou planilha.
- `features`: sinais historicos calculados antes de cada partida.
- `previsoes`: probabilidades, classe V/E/D, gols previstos e classe derivada dos gols.

Campos de gols em `previsoes`:

- `gols_mandante_previstos`
- `gols_visitante_previstos`
- `classe_prevista_gols`
- `placar_mandante_previsto`
- `placar_visitante_previsto`

`gols_*_previstos` sao expectativas decimais do modelo, uteis para medias e analises. Para exibir um placar no BI, use `placar_mandante_previsto` e `placar_visitante_previsto`, que sao inteiros arredondados. A `classe_prevista_gols` e calculada a partir desses inteiros; portanto, quando ela for `E`, o placar exibido sera igual, como `1 x 1`.

## Integridade e duplicidade

As tabelas usam chaves unicas por time, partida, estatistica, feature e previsao. Os importadores usam upsert: executar uma acao novamente atualiza os dados e nao cria uma segunda linha para o mesmo identificador. Os 31 times atuais da API/DW sao preservados pelos IDs oficiais; clubes historicos sem equivalente atual continuam cadastrados porque sao referenciados por partidas antigas.

A sincronizacao da API pode atualizar o placar de uma partida que antes estava futura. Depois de sincronizar, gere features e atualize previsoes para refletir o estado atual.

## Validacao do modelo

No modo de desenvolvimento, o treinamento testa a temporada de 2025. Em
produção, a seleção usa walk-forward nas temporadas disponíveis desde 2023 e
considera apenas temporadas completas para escolher a configuração. As features
usadas no artefato são pré-jogo. O modelo de gols é auxiliar: ele gera uma
estimativa de placar, e `classe_prevista_gols` é calculada comparando os dois
gols previstos. A classe principal continua sendo a previsão V/E/D do
classificador.

Nao interprete MAE de gols como acuracia de placar exato. Para o BI, use os gols previstos como estimativa numerica e os gols reais de `partidas` para analise historica.

## Observações da varredura de assertividade

No benchmark walk-forward de 13/10/2026, a melhor combinação foi Extra Trees
treinado desde 2018: 49,82% de assertividade média nas temporadas completas de
2023 a 2025, contra 48,16% do baseline de classe majoritária; a assertividade
balanceada foi 39,79%. A diferença para o baseline é pequena e não prova uma
vantagem consistente. Os 51,17% observados em 2026 são parciais e não participam
da escolha do modelo. Esse benchmark comparativo usa 180 árvores nos modelos de
árvore e 160 estimadores no XGBoost; o retreino final usa 1.800 e 800,
respectivamente, portanto os números anuais servem para ranquear candidatos e
não são a medição exata do artefato final.

Das previsões persistidas de 2026, só 33 têm registro anterior ao início das
partidas; nelas houve 18 acertos (54,55%). As demais previsões históricas foram
gravadas depois do início dos jogos e não são válidas para medir previsão ao vivo.

Na validação walk-forward do modelo atual, a rodada 14 teve 22 acertos em 40
jogos (55%) somando 2023 a 2026 — variou de 70% em 2023 para 40% em 2026, sem
indicar um padrão estável. As rodadas 20 e 23 tiveram resultados inferiores
(25% e 27,5% em 40 jogos cada), associados a menos vitórias dos mandantes; a
amostra ainda é pequena para concluir que o número da rodada cause o erro.

O ETL já coleta estatísticas individuais disponíveis no shotmap/posições médias:
há dados em 299 de 299 partidas concluídas de 2026 e nenhuma partida histórica
com esses registros. Esses dados são pós-jogo, não escalações pré-jogo; por isso
ainda não são usados como features de previsão. Uma nova tela de coleta só fará
sentido se houver uma fonte histórica de escalações, lesões e suspensões
disponíveis antes do início das partidas.

## Power BI

Conecte o Power BI ao PostgreSQL e use principalmente:

- `partidas` para gols reais e calendario;
- `times` para nomes;
- `previsoes` para probabilidades, resultado previsto e gols estimados;
- `features` para analises de forma historica.

No Data Warehouse, use `time_partida` como tabela associativa entre `d_times` e `fato_partidas`. Cada partida gera uma linha para o mandante e outra para o visitante; `tipo` assume `mandante` ou `visitante`. Relacione `d_times.id_time` com `time_partida.id_time` e `fato_partidas.id_partida` com `time_partida.id_partida` (1:N em ambos os casos). A carga de `sp_atualizar_dw()` atualiza essas associações sem duplicá-las.

Para comparar previsao e realidade, use a view `vw_bi_previsto_real`. Ela ja traz `placar_*_previsto`, `gols_*_real`, `classe_prevista`, `classe_prevista_gols` e `classe_real` na mesma linha.

Na view, `classe_prevista` e a decisao do classificador V/E/D. `classe_prevista_gols` e calculada a partir do placar inteiro previsto. `classe_real` e calculada dos gols reais gravados em `partidas`. Assim, o BI pode comparar diretamente previsao e resultado ocorrido.

Uma medida de gols por time pode somar `partidas.gols_mandante` quando o time for mandante e `partidas.gols_visitante` quando for visitante.

## Solucao de problemas

- **Token ausente**: configure `BSD_API_TOKEN` no `.env`.
- **Banco indisponivel**: confira PostgreSQL, porta, usuario, senha e banco em `config.py`.
- **Nenhuma previsao**: sincronize partidas futuras, gere features e treine o modelo.
- **Coluna inexistente em previsoes**: o `Predictor` cria as colunas novas automaticamente; o schema atualizado tambem esta em `database/create.sql`.
