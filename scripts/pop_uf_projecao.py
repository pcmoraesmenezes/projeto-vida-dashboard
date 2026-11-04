"""População total (sexo 'Ambos', soma de todas as idades) por estado e ano, da projeção do IBGE já agregada no
projeto (ibge_pop.csv). Só leitura. Saída: CSV (ano, uf, pop) no stdout, incluindo linhas de Brasil e regiões,
que o painel descarta. Cobre 2000 a 2070, inclusive 2022 e 2023, que faltam nas estimativas municipais."""
import sys
import pandas as pd

D = "/home/publico/projeto_vida/saidas/agregados/"
p = pd.read_csv(D + "ibge_pop.csv", dtype={"uf": str, "sexo": str})
p[p["sexo"] == "Ambos"].groupby(["ano", "uf"], as_index=False)["pop"].sum().to_csv(sys.stdout, index=False)
