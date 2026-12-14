"""Grava em data/ as séries de extrair_series.py e a lista de locais do IHME.
Uso: python3 scripts/gravar_series.py SERIES.json GBD_OBITOS.csv"""
import json
import sys
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parents[1] / "data"
series = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
gbd = pd.read_csv(sys.argv[2])
perfil = json.loads((D / "perfil_agregados.json").read_text(encoding="utf-8"))
amostras = json.loads((D / "amostras.json").read_text(encoding="utf-8"))

pd.DataFrame(series["sib"]).to_csv(D / "series_sib.csv", index=False)
pd.DataFrame(series["tiss"]).to_csv(D / "series_tiss.csv", index=False)

tabela = series["tiss_tabela"]
perfil["tiss_cons_eventos.csv"].update(linhas=tabela["linhas"], colunas=tabela["colunas"])
amostras["agregados"]["tiss_cons_eventos.csv"] = {"colunas": tabela["colunas"], "linhas": tabela["amostra"]}

locais = sorted(gbd["local"].unique())
perfil["gbd_obitos.csv"]["locais"] = locais
perfil["gbd_obitos.csv"]["locais_sem_causa_respiratoria"] = [
    x for x in locais if not gbd.loc[gbd["local"] == x, "causa"].str.contains("respirat").any()]

(D / "perfil_agregados.json").write_text(json.dumps(perfil), encoding="utf-8")
(D / "amostras.json").write_text(json.dumps(amostras, ensure_ascii=False), encoding="utf-8")
