"""Totais por município de residência e ano, direto do dado de origem. Só leitura.
Saída: CSV no stdout (base, ano, cod, valor) e, no stderr, o total por ano e quantos ficaram sem município.
  sim: óbitos por município de residência (1979 a 2024). Antes de 1996 a coluna é MUNIRES (7 dígitos),
       depois CODMUNRES (6 dígitos). Código terminado em 0000 é "município ignorado" da UF e fica de fora.
  sih: internações do SUS por município de residência (2000 a 2024), lidas dos parquet já gerados."""
import glob
import sys
import pandas as pd

RAIZ = "/home/publico/projeto_vida/"
ALVO = sys.argv[1] if len(sys.argv) > 1 else "tudo"  # "sim", "sih" ou "tudo"
saida, sem = [], []


def normaliza(s):
    s = s.astype(str).str.strip().str.strip('"')
    return s.where(s.str.fullmatch(r"\d{6,7}"), None).str[:6]


def nomes(ano):
    """Nomes das colunas. 2022 e 2023 vêm sem linha de cabeçalho; o projeto empresta os nomes de 2021 (2022,
    mesmo layout de 87 colunas) e de 2024 (2023, truncado em 86), como em scripts/agg_sim.R."""
    def cab(a):
        pasta = "cid9" if a < 1996 else "cid10"
        return pd.read_csv(f"{RAIZ}sim/{pasta}/Mortalidade_Geral_{a}.csv", sep=";", nrows=0, dtype=str,
                           encoding="latin-1").columns.tolist()
    if ano == 2022:
        return cab(2021)
    if ano == 2023:
        return cab(2024)[:86]
    return None


for ano in (range(1979, 2025) if ALVO in ("sim", "tudo") else []):
    pasta = "cid9" if ano < 1996 else "cid10"
    col = "MUNIRES" if ano < 1996 else "CODMUNRES"
    caminho = f"{RAIZ}sim/{pasta}/Mortalidade_Geral_{ano}.csv"
    nm = nomes(ano)
    if nm is None:
        df = pd.read_csv(caminho, sep=";", usecols=[col], dtype=str, encoding="latin-1")
    else:
        df = pd.read_csv(caminho, sep=";", header=None, names=nm, usecols=[col], dtype=str, encoding="latin-1")
    cod = normaliza(df[col])
    ign = cod.isna() | cod.str.endswith("0000", na=False)
    g = cod[~ign].value_counts().rename_axis("cod").reset_index(name="valor")
    g.insert(0, "ano", ano); g.insert(0, "base", "sim")
    saida.append(g)
    print(f"sim {ano} total={len(df)} sem_municipio={int(ign.sum())}", file=sys.stderr, flush=True)

arqs = sorted(glob.glob(RAIZ + "saidas/sih_2000_2024/sih_[A-Z][A-Z]_[0-9][0-9][0-9][0-9].parquet")) if ALVO in ("sih", "tudo") else []
partes = []
for f in arqs:
    # cada AIH aparece uma vez por diagnóstico (principal e secundários): só o principal conta a internação
    p = pd.read_parquet(f, columns=["ano", "munic", "internacoes", "diagnostico"])
    p = p[p["diagnostico"] == "principal"]
    partes.append(p.groupby(["ano", "munic"], as_index=False)["internacoes"].sum())
sih = pd.concat(partes).groupby(["ano", "munic"], as_index=False)["internacoes"].sum()
sih["cod"] = normaliza(sih["munic"])
for ano, d in sih.groupby("ano"):
    ign = d["cod"].isna() | d["cod"].str.endswith("0000", na=False)
    print(f"sih {ano} total={int(d['internacoes'].sum())} sem_municipio={int(d.loc[ign, 'internacoes'].sum())}",
          file=sys.stderr, flush=True)
v = sih[sih["cod"].notna() & ~sih["cod"].str.endswith("0000", na=False)]
v = v.groupby(["ano", "cod"], as_index=False)["internacoes"].sum()
v.columns = ["ano", "cod", "valor"]
v.insert(0, "base", "sih")
saida.append(v)
pd.concat(saida).to_csv(sys.stdout, index=False)
