"""Perfil dos agregados do Projeto Vida: linhas, colunas, faixa de anos, total por ano e por UF.
Roda na m6 (somente leitura). Saida: JSON no stdout."""
import json
import sys
import pandas as pd

D = "/home/publico/projeto_vida/saidas/agregados/"
# arquivo: (coluna de medida, coluna de UF ou None)
ARQ = {
    "sim_obitos.csv": ("obitos", "uf"),
    "sihsus_internacoes.csv": ("internacoes", "uf"),
    "tiss_cons_eventos.csv": ("eventos", "uf"),
    "sib_vinculos.csv": ("vinculos", "uf"),
    "ibge_pop.csv": ("pop", "uf"),
    "ibge_pop_municipio.csv": ("pop", "uf"),
    "wpp_pop.csv": ("pop", None),
    "who_obitos.csv": ("obitos", None),
    "gbd_obitos.csv": ("val", None),
    "tabuas_soa_iba.csv": ("qx", None),
}
out = {}
for arq, (medida, uf) in ARQ.items():
    cols = pd.read_csv(D + arq, nrows=0).columns.tolist()
    usar = ["ano", medida] + ([uf] if uf else [])
    if arq == "sib_vinculos.csv":
        usar.append("situacao")
    if "mes" in cols:
        usar.append("mes")
    df = pd.read_csv(D + arq, usecols=usar, dtype={"uf": str})
    n_linhas = int(len(df))  # linhas do arquivo, antes de qualquer filtro
    if arq == "sib_vinculos.csv":
        df = df[df["situacao"] == "ativo"]  # só vínculos ativos; o total geral soma ativos e inativos
    info = {"linhas": n_linhas, "colunas": cols, "medida": medida,
            "ano_min": int(df["ano"].min()), "ano_max": int(df["ano"].max())}
    if arq not in ("tabuas_soa_iba.csv", "gbd_obitos.csv"):
        info["por_ano"] = {int(k): float(v) for k, v in df.groupby("ano")[medida].sum().items()}
    info["anos_distintos"] = int(df["ano"].nunique())
    if "mes" in df.columns:  # quantos meses cada ano tem: menos de 12 = ano incompleto
        info["meses_por_ano"] = {int(k): int(v) for k, v in df.groupby("ano")["mes"].nunique().items()}
    if uf and arq in ("sim_obitos.csv", "sihsus_internacoes.csv", "tiss_cons_eventos.csv",
                                  "sib_vinculos.csv", "ibge_pop_municipio.csv"):
        g = df.groupby(["ano", uf])[medida].sum()
        info["por_uf_ano"] = [[int(a), str(u), float(v)] for (a, u), v in g.items()]
    out[arq] = info
    print("ok", arq, file=sys.stderr)
json.dump(out, sys.stdout)
