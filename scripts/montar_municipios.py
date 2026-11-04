"""Junta as tabelas por município (TISS e IBGE, SIM e SIH, SIB) em data/municipios.csv, com o código de 6 dígitos.
Uso: python3 scripts/montar_municipios.py BRUTO.csv SIB.txt
  BRUTO.csv: saída de agg_municipios_bruto.py (sim e sih)
  SIB.txt:   linhas "arquivo;municipio;n" de agg_sib_municipio.sh (um arquivo por UF)
Confere o resultado contra os totais dos agregados e imprime a diferença."""
import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
D = RAIZ / "data"
bruto = pd.read_csv(sys.argv[1], dtype={"cod": str})
base = pd.read_csv(D / "municipios_tiss_ibge.csv", dtype={"cod": str})
base["cod"] = base["cod"].str[:6]
sib = pd.read_csv(sys.argv[2], sep=";", header=None, names=["arq", "cod", "n"], dtype={"cod": str})
sem_sib = int(sib.loc[sib["cod"] == "SEM", "n"].sum())
sib = sib[sib["cod"] != "SEM"].copy()
sib["cod"] = sib["cod"].str[:6]
sib = sib[~sib["cod"].str.endswith("0000")]
sib = sib.groupby("cod", as_index=False)["n"].sum()
sib.insert(0, "base", "sib"); sib.insert(1, "ano", 2026); sib = sib.rename(columns={"n": "valor"})
tudo = pd.concat([base, bruto, sib[["base", "ano", "cod", "valor"]]], ignore_index=True)
tudo = tudo.groupby(["base", "ano", "cod"], as_index=False)["valor"].sum()
tudo.to_csv(D / "municipios.csv", index=False)

perfil = json.loads((D / "perfil_agregados.json").read_text(encoding="utf-8"))
ref = {"sim": "sim_obitos.csv", "sih": "sihsus_internacoes.csv", "tiss": "tiss_cons_eventos.csv",
       "sib": "sib_vinculos.csv", "ibge": "ibge_pop_municipio.csv"}
print("base: municípios, anos, linhas | cobertura dos totais do agregado (soma por município ÷ total)")
for b, arq in ref.items():
    t = tudo[tudo["base"] == b]
    soma = t.groupby("ano")["valor"].sum()
    tot = pd.Series({int(k): v for k, v in perfil[arq]["por_ano"].items()})
    cob = (soma / tot.reindex(soma.index)).dropna()
    print(f"{b}: {t['cod'].nunique()} mun, {t['ano'].nunique()} anos, {len(t)} linhas | "
          f"cobertura min {cob.min():.4f} max {cob.max():.4f} (anos comparados: {len(cob)})")
print("SIB sem município:", sem_sib)
