"""Totais das fontes corrigidas: internações em planos por evento e óbitos de 2024 por município.
Roda na máquina do projeto, só leitura. Saída: JSON no stdout."""
import json
import sys

import pandas as pd

S = "/home/publico/projeto_vida/saidas/"
TISS = S + "tiss_evento_2015_2024/tiss_hosp_2015_2024_agregado.csv"
SIM = S + "ana_23nov/sim_municipio_v2/"

partes = [c.fillna("").groupby(["ano", "cod_municipio_benef"], as_index=False)["eventos_distintos_base"].sum()
          for c in pd.read_csv(TISS, usecols=["ano", "cod_municipio_benef", "eventos_distintos_base"],
                               dtype={"cod_municipio_benef": str}, chunksize=1_000_000)]
tiss = pd.concat(partes).groupby(["ano", "cod_municipio_benef"], as_index=False).sum()

sim = pd.read_parquet(SIM + "sim_obitos_municipio_v2.parquet", columns=["ano", "cod_mun_res", "uf", "obitos"])
sim = sim[sim["ano"] == 2024].fillna({"cod_mun_res": "", "uf": -1})
sim = sim.groupby(["uf", "cod_mun_res"], as_index=False)["obitos"].sum()
with open(SIM + "sim_obitos_uf_v2.csv", "rb") as f:
    sim_linhas = sum(1 for _ in f) - 1

json.dump({"tiss": tiss.values.tolist(), "sim_2024": sim.values.tolist(), "sim_linhas": sim_linhas},
          sys.stdout, default=int)
