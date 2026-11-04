"""Internações do SUS por município de residência e ano de competência, direto dos .dbc do DATASUS. Só leitura.
Mesmas regras do sih_rd_abi.py (validado contra o TabNet): fora a AIH de longa permanência (IDENT = 5), ano pela
competência (ANO_CMPT), município de residência (MUNIC_RES, 6 dígitos, só código válido).
Uso (na máquina do projeto, Python 3.9):
  python3 -I - ANOS [UFS] [--controle] < agg_sih_municipio_dbc.py > saida.csv
    ANOS: lista separada por vírgula, ex. 2025,2026. UFS: siglas separadas por vírgula (padrão: todas).
    --controle: no fim compara com o parquet já gerado (saidas/sih_2000_2024) para os mesmos ano e UFs.
Saída: CSV base,ano,cod,valor (base = sih). Cada linha de 'valor' é uma internação (uma linha do .dbc)."""
import collections
import glob
import os
import re
import sys
import tempfile
from multiprocessing import Pool

RAIZ = "/home/publico/projeto_vida/"
VALIDO = re.compile(r"^[1-5][0-9]{5}$")


def processa(caminho):
    from dbfread import DBF
    from pyreaddbc import dbc2dbf
    tmp = tempfile.mkdtemp(prefix="sihdbc_")
    dbf = os.path.join(tmp, "x.dbf")
    try:
        dbc2dbf(caminho, dbf)
        cont = collections.Counter()
        total = longa = 0
        for r in DBF(dbf, encoding="iso-8859-1", char_decode_errors="ignore", load=False):
            total += 1
            if str(r.get("IDENT", "")).strip() == "5":
                longa += 1
                continue
            mun = str(r.get("MUNIC_RES", "") or "")[:6]
            ano = str(r.get("ANO_CMPT", "") or "").strip()
            cont[(int(ano) if ano.isdigit() else 0, mun if VALIDO.match(mun) else "IGN")] += 1
        return os.path.basename(caminho), total, longa, cont
    finally:
        for f in glob.glob(os.path.join(tmp, "*")):
            os.unlink(f)
        os.rmdir(tmp)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    controle = "--controle" in sys.argv
    anos = [int(a) for a in args[0].split(",")]
    ufs = args[1].split(",") if len(args) > 1 else None
    arqs = []
    for a in anos:
        for f in sorted(glob.glob(f"{RAIZ}sihsus/RD??{a % 100:02d}??.dbc")):
            if ufs is None or os.path.basename(f)[2:4] in ufs:
                arqs.append(f)
    print(f"{len(arqs)} arquivos", file=sys.stderr, flush=True)
    soma = collections.Counter()
    with Pool(int(os.environ.get("TRABALHADORES", "3"))) as p:
        for i, (nome, total, longa, cont) in enumerate(p.imap_unordered(processa, arqs), 1):
            soma.update(cont)
            print(f"[{i}/{len(arqs)}] {nome} linhas={total} longa_perm={longa} contadas={sum(cont.values())}",
                  file=sys.stderr, flush=True)
    print("base,ano,cod,valor")
    for (ano, mun), n in sorted(soma.items()):
        if mun != "IGN" and ano:
            print(f"sih,{ano},{mun},{n}")
    if controle:
        import pandas as pd
        ref = []
        for a in anos:
            for f in sorted(glob.glob(f"{RAIZ}saidas/sih_2000_2024/sih_[A-Z][A-Z]_{a}.parquet")):
                if ufs is None or os.path.basename(f)[4:6] in ufs:
                    d = pd.read_parquet(f, columns=["ano", "munic", "internacoes", "diagnostico"])
                    ref.append(d[d["diagnostico"] == "principal"].groupby(["ano", "munic"])["internacoes"].sum())
        r = pd.concat(ref).groupby(level=[0, 1]).sum() if ref else pd.Series(dtype=float)
        meu = pd.Series({(a, m): n for (a, m), n in soma.items() if m != "IGN"})
        j = pd.concat([meu.rename("meu"), r.rename("parquet")], axis=1).fillna(0)
        print(f"CONTROLE municipios={len(j)} meu={int(j['meu'].sum())} parquet={int(j['parquet'].sum())} "
              f"municipios_diferentes={int((j['meu'] != j['parquet']).sum())}", file=sys.stderr)
