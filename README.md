# Projeto Vida: painel dos dados

Painel em Streamlit que mostra os dados de mortalidade, internações, planos de saúde e população reunidos
no Projeto Vida: de onde vêm, de quando são, onde estão no país (estados e municípios), como é um registro
e como as bases se cruzam. Não traz resultados de análise.

## Como rodar

```
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

Testes (exercitam cada seção, seletor e combinação de mapa) e conferência visual das figuras:

```
python3 -m pytest tests
python3 tests/render_mapas.py SAIDA_DIR   # precisa do pacote kaleido
```

## Publicar o painel (Streamlit Community Cloud)

O painel só lê arquivos de `data/` e não precisa de acesso à máquina do projeto, então pode rodar na nuvem.
Conferido em ambiente novo, instalando só `requirements.txt` (Streamlit 1.65, Plotly 7.1, pandas 2.3, numpy 2.2):
todas as seções abrem sem erro, e o mapa municipal leva cerca de 0,8 s para montar e envia cerca de 3,6 MB ao
navegador a cada redesenho.

1. Em share.streamlit.io, entrar com a conta do GitHub dona do repositório e escolher "New app".
2. Repositório `projeto-vida-dashboard`, branch `main`, arquivo principal `app/streamlit_app.py`.
3. O tema escuro vem de `.streamlit/config.toml`. Não há segredo nem variável de ambiente.
4. Repositório privado funciona se a conta do Streamlit tiver acesso a ele; o link do app pode ser aberto ou restrito.

## O que há em cada pasta

- `app/`: o painel (`streamlit_app.py`) e as figuras (`mapas.py`).
- `data/`: tudo que o painel lê. Nada é digitado na tela; todo número é calculado destes arquivos.
  - `perfil_agregados.json`: linhas, anos, totais por ano e por UF das 10 tabelas agregadas.
  - `municipios.csv`: total por município e ano (base, ano, código IBGE de 6 dígitos, valor) de óbitos,
    internações no SUS, internações em planos, vínculos com planos e população.
  - `fontes.csv`: de onde veio cada base (o que não foi conferido diz "Não verificado").
  - `amostras.json`: linhas reais do dado bruto e dos agregados.
  - `uf.geojson`, `municipios.geojson`, `municipios_nomes.csv`: malha e nomes do IBGE.
- `scripts/`: como os arquivos de `data/` foram gerados na máquina do projeto, só leitura.

## Como os dados foram gerados

| Arquivo | Script | Entrada |
|---|---|---|
| `perfil_agregados.json` | `scripts/perfil_agregados.py` | agregados do projeto |
| `municipios.csv` (TISS e IBGE) | `scripts/perfil_municipios.py` | agregados do projeto |
| `municipios.csv` (óbitos e internações no SUS) | `scripts/agg_municipios_bruto.py` | arquivos brutos do SIM e parquet do SIH |
| `municipios.csv` (internações no SUS, 2025 e 2026) | `scripts/agg_sih_municipio_dbc.py` | arquivos `.dbc` do DATASUS |
| `pop_uf_projecao.csv` | `scripts/pop_uf_projecao.py` | agregado de população por estado |
| `municipios.csv` (vínculos com planos) | `scripts/agg_sib_municipio.sh` | arquivos do SIB por UF |
| `municipios.csv` (montagem e conferência) | `scripts/montar_municipios.py` | saídas dos três acima |
| `series_sib.csv`, `series_tiss.csv` e amostra por evento | `scripts/extrair_series.py` e `scripts/gravar_series.py` | vínculos em junho, número da ANS e agregado por evento |
| `conferencias.csv` | escrito à mão | resultado das conferências contra outras fontes |
| `situacao.md` | escrito à mão | o que foi feito, o que aguarda validação e os próximos passos (marcar com `[x]`) |
| correções de planos, óbitos de 2024, SIH estimado e GBD | `scripts/extrair_correcoes.py` e `scripts/aplicar_correcoes.py` | agregado por evento, SIM de 2024, linhas estimadas do SIH e agregado do IHME |

Observações sobre os dados:

- Os arquivos do SIM de 2022 e 2023 vêm sem linha de cabeçalho; os nomes das colunas vêm de 2021 e de 2024.
- `estimativas_sih.csv` diz quais meses do SIH são estimados; o painel avisa na tela.
- No parquet do SIH cada internação aparece uma vez por diagnóstico; só o principal conta a internação.
- A população por município do IBGE não tem 2022 e 2023. A taxa por 100 mil habitantes só existe nos anos com
  população, é bruta (sem ajuste por idade) e é uma visão exploratória.
- A população por estado vem da projeção do IBGE (uma série só, de 2000 a 2024 e além). A população por município
  vem das estimativas municipais, que de 2015 a 2021 e de 2024 em diante são de revisões diferentes (a soma por
  estado difere da projeção em até 10% nos anos antigos); por isso a taxa por município só existe nesses anos e
  não deve ser comparada entre as duas fases.
- Ano incompleto (o SIH de 2026 tem 7 meses) aparece no mapa com aviso e fica de fora da taxa.
- Município com menos de 5 casos fica cinza no mapa.
