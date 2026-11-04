"""Totais por município e ano das bases que têm município no agregado (TISS e IBGE).
Roda na máquina do projeto, só leitura. Saída: CSV no stdout (base, ano, cod_municipio, valor)."""
import sys
import pandas as pd

D = "/home/publico/projeto_vida/saidas/agregados/"
saida = []
t = pd.read_csv(D + "tiss_cons_eventos.csv", usecols=["ano", "cod_municipio_benef", "eventos"],
                dtype={"cod_municipio_benef": str})
t = t[t["cod_municipio_benef"].fillna("").str.len() == 6]  # sem município fica de fora
g = t.groupby(["ano", "cod_municipio_benef"], as_index=False)["eventos"].sum()
g.columns = ["ano", "cod", "valor"]
g.insert(0, "base", "tiss")
saida.append(g)
i = pd.read_csv(D + "ibge_pop_municipio.csv", usecols=["ano", "cod_municipio", "pop"], dtype={"cod_municipio": str})
g = i.groupby(["ano", "cod_municipio"], as_index=False)["pop"].sum()
g.columns = ["ano", "cod", "valor"]
g.insert(0, "base", "ibge")
saida.append(g)
pd.concat(saida).to_csv(sys.stdout, index=False)
print("linhas", sum(len(x) for x in saida), file=sys.stderr)
