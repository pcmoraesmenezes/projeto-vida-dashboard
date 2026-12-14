"""Aplica sobre data/ as fontes corrigidas.
Uso: python3 scripts/aplicar_correcoes.py EXTRATO.json PASTA_SIH_ESTIMADO GBD_OBITOS.csv
  EXTRATO.json:      saída de extrair_correcoes.py
  PASTA_SIH_ESTIMADO: pasta com linhas_estimadas.csv e linhas_retiradas.csv
  GBD_OBITOS.csv:    agregado do IHME com o México"""
import json
import sys
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parents[1] / "data"
# único arquivo do TISS que estava incompleto na primeira extração
UF_DO_ARQUIVO_INCOMPLETO = "MG"

extrato = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
sih_dir, gbd = Path(sys.argv[2]), pd.read_csv(sys.argv[3])
perfil = json.loads((D / "perfil_agregados.json").read_text(encoding="utf-8"))
if "faltam_na_tabela" in perfil["tiss_cons_eventos.csv"]:
    sys.exit("data/ já tem as correções; aplicar de novo somaria o SIH estimado duas vezes")
mun = pd.read_csv(D / "municipios.csv", dtype={"cod": str})


def com_municipio(df):
    return df[df["cod"].str.fullmatch(r"\d{6}") & ~df["cod"].str.endswith("0000")]


# planos: cada evento uma vez
ev = pd.DataFrame(extrato["tiss"], columns=["ano", "cod", "valor"])
info = perfil["tiss_cons_eventos.csv"]
faltavam = 0
for ano, total in ev.groupby("ano")["valor"].sum().items():
    dif = int(total) - int(info["por_ano"][str(ano)])
    if dif:
        faltavam += dif
        info["por_ano"][str(ano)] = float(total)
        linha = next(r for r in info["por_uf_ano"] if r[0] == ano and r[1] == UF_DO_ARQUIVO_INCOMPLETO)
        linha[2] += dif
info["faltam_na_tabela"] = faltavam
ev_mun = ev[ev["cod"].str.len() == 6].assign(base="tiss")
mun = mun[~((mun["base"] == "tiss") & mun["ano"].isin(ev["ano"].unique()))]

# óbitos de 2024
sim = pd.DataFrame(extrato["sim_2024"], columns=["uf", "cod", "valor"])
info = perfil["sim_obitos.csv"]
info["linhas"] = extrato["sim_linhas"]
info["por_ano"]["2024"] = float(sim["valor"].sum())
por_uf = sim[sim["uf"] > 0].groupby("uf")["valor"].sum()
info["por_uf_ano"] = [r for r in info["por_uf_ano"] if r[0] != 2024] + \
                     [[2024, str(int(u)), float(v)] for u, v in por_uf.items()]
sim_mun = com_municipio(sim.assign(cod=sim["cod"].str[:6]))
sim_mun = sim_mun.groupby("cod", as_index=False)["valor"].sum().assign(base="sim", ano=2024)
mun = mun[~((mun["base"] == "sim") & (mun["ano"] == 2024))]

# internações no SUS: sai quem se internou fora do estado, entra a estimativa do mês inteiro
partes = []
for arq, sinal, nome in (("linhas_retiradas.csv", -1, "retirado"), ("linhas_estimadas.csv", 1, "estimado")):
    t = pd.read_csv(sih_dir / arq, dtype={"munic": str})
    t = t[t["diagnostico"] == "principal"]
    partes.append(t.assign(valor=sinal * t["internacoes"], tipo=nome, cod=t["munic"].str[:6]))
aj = pd.concat(partes)
resumo = aj.assign(valor=aj["valor"].abs()).pivot_table(index=["ano", "mes", "uf"], columns="tipo", values="valor",
                                                       aggfunc="sum", fill_value=0)
resumo.reset_index().to_csv(D / "estimativas_sih.csv", index=False)
aj = com_municipio(aj)[["ano", "cod", "valor"]].assign(base="sih")

mun = pd.concat([mun, ev_mun, sim_mun, aj], ignore_index=True)
mun = mun.groupby(["base", "ano", "cod"], as_index=False)["valor"].sum()
mun = mun[mun["valor"] > 1e-9]
mun[["base", "ano", "cod", "valor"]].to_csv(D / "municipios.csv", index=False, float_format="%.12g")

info = perfil["gbd_obitos.csv"]
info["linhas"] = len(gbd)
info["ano_min"], info["ano_max"] = int(gbd["ano"].min()), int(gbd["ano"].max())
info["anos_distintos"] = int(gbd["ano"].nunique())
(D / "perfil_agregados.json").write_text(json.dumps(perfil), encoding="utf-8")
print("eventos que faltavam:", faltavam, "| óbitos 2024:", int(perfil["sim_obitos.csv"]["por_ano"]["2024"]),
      "| GBD linhas:", len(gbd))
