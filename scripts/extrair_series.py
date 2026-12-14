"""Séries dos vínculos em junho e das internações em planos por evento, e a amostra do agregado por evento.
Roda na máquina do projeto, só leitura. Saída: JSON no stdout."""
import json
import sys

import pandas as pd

S = "/home/publico/projeto_vida/saidas/"
TISS = S + "tiss_evento_2015_2024/tiss_hosp_2015_2024_agregado.csv"

sib = pd.read_csv(S + "sib/amp/ampliada.csv", usecols=["ano", "vinculos_estrita", "vinculos_ampliada"])
sib = sib.groupby("ano").sum()
ans = pd.read_csv("/home/publico/projeto_vida/ans/ans_junho_tabnet.csv").set_index("ano")["ans"]
sib = sib.join(ans).round().astype("int64").reset_index()

partes, linhas, amostra, colunas = [], 0, None, None
usar = ["ano", "cid_1", "eventos_distintos_base", "obito_41_43_base", "obito_41_67_base"]
for c in pd.read_csv(TISS, dtype=str, keep_default_na=False, chunksize=1_000_000):
    if amostra is None:
        colunas, amostra = list(c.columns), c.head(5).values.tolist()
    linhas += len(c)
    t = c[usar].astype({k: "int64" for k in usar if k not in ("cid_1",)})
    t["com_diagnostico"] = t["eventos_distintos_base"].where(t["cid_1"] != "SEM_CID", 0)
    partes.append(t.drop(columns="cid_1").groupby("ano").sum())
tiss = pd.concat(partes).groupby("ano").sum().reset_index()
tiss.columns = ["ano", "eventos", "obitos_sem_gestacao", "obitos", "com_diagnostico"]

json.dump({"sib": sib.to_dict("records"), "tiss": tiss.to_dict("records"),
           "tiss_tabela": {"linhas": linhas, "colunas": colunas, "amostra": amostra}}, sys.stdout, default=int)
