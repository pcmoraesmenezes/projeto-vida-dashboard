"""Testes dos dados que o painel lê: formato, cobertura contra os totais dos agregados e faixas plausíveis.
Os limites de cobertura são os medidos na montagem (scripts/montar_municipios.py), com folga pequena."""
import json
from pathlib import Path

import pandas as pd
import pytest

D = Path(__file__).resolve().parents[1] / "data"
mun = pd.read_csv(D / "municipios.csv", dtype={"cod": str})
perfil = json.loads((D / "perfil_agregados.json").read_text(encoding="utf-8"))
popproj = pd.read_csv(D / "pop_uf_projecao.csv")
malha = json.loads((D / "municipios.geojson").read_text(encoding="utf-8"))
com_poligono = {f["properties"]["codarea"][:6] for f in malha["features"]}
nomes = pd.read_csv(D / "municipios_nomes.csv", dtype=str)

ARQ = {"sim": "sim_obitos.csv", "sih": "sihsus_internacoes.csv", "tiss": "tiss_cons_eventos.csv",
       "sib": "sib_vinculos.csv", "ibge": "ibge_pop_municipio.csv"}
# cobertura mínima da soma por município contra o total do agregado (medida em 04/11/2026, com folga)
COBERTURA_MIN = {"sim": 0.975, "sih": 0.96, "tiss": 0.965, "sib": 0.999, "ibge": 0.999}


def total(base):
    return mun[mun["base"] == base].groupby("ano")["valor"].sum()


def test_formato():
    assert list(mun.columns) == ["base", "ano", "cod", "valor"]
    assert set(mun["base"]) == set(ARQ)
    assert mun["cod"].str.fullmatch(r"\d{6}").all()
    assert (mun["valor"] >= 0).all()
    assert not mun.duplicated(["base", "ano", "cod"]).any()


@pytest.mark.parametrize("base", list(ARQ))
def test_cobertura_contra_o_agregado(base):
    ref = pd.Series({int(k): v for k, v in perfil[ARQ[base]]["por_ano"].items()})
    soma = total(base)
    comum = soma.index.intersection(ref.index)
    assert len(comum) > 0
    cob = soma[comum] / ref[comum]
    assert cob.min() >= COBERTURA_MIN[base], (base, cob.idxmin(), cob.min())
    assert cob.max() <= 1.0001, (base, cob.idxmax(), cob.max())


@pytest.mark.parametrize("base", list(ARQ))
def test_poucos_codigos_sem_poligono_nos_anos_recentes(base):
    t = mun[(mun["base"] == base) & (mun["ano"] >= 2010)]
    fora = t.loc[~t["cod"].isin(com_poligono), "valor"].sum() / t["valor"].sum()
    assert fora < 0.01, (base, fora)


def test_so_um_municipio_sem_poligono_na_lista_de_nomes():
    sem = set(nomes["cod7"].str[:6]) - com_poligono
    assert sem == {"510183"}, sem


def test_populacao_por_estado_completa():
    assert popproj["uf"].nunique() == 27
    por_ano = popproj.groupby("ano")["uf"].nunique()
    assert (por_ano[(por_ano.index >= 2000) & (por_ano.index <= 2030)] == 27).all()
    assert {2022, 2023} <= set(popproj["ano"])
    br_2019 = popproj[popproj["ano"] == 2019]["pop"].sum()
    assert 200e6 < br_2019 < 215e6


def test_populacao_estado_igual_soma_municipal_em_2024():
    m = mun[(mun["base"] == "ibge") & (mun["ano"] == 2024)]
    assert m["valor"].sum() == popproj[popproj["ano"] == 2024]["pop"].sum()


def test_taxas_brutas_brasil_em_faixa_plausivel():
    pop = popproj.groupby("ano")["pop"].sum()
    obitos, internacoes = total("sim"), total("sih")
    assert 550 < obitos[2019] / pop[2019] * 1e5 < 720          # mortalidade bruta de cerca de 6 por mil
    assert obitos[2021] > obitos[2019]                          # a covid aparece em 2021
    assert 4000 < internacoes[2019] / pop[2019] * 1e5 < 7500   # internações no SUS por 100 mil habitantes


def test_sih_atual_bate_com_a_tabela_de_resumo_do_projeto():
    """Valores de saidas/sih_2000_2024/resumo_por_ano.csv (conferidos na máquina do projeto em 04/11/2026)."""
    s = total("sih")
    # 1 internação sem município de residência válido; o restante é o resumo mais a estimativa de RR
    assert s[2000] == pytest.approx(11_937_323 - 1 + 15_623.17 - 9_295, abs=0.01)
    assert s[2008] == 10_743_603       # nenhuma sem município


def test_sih_2025_e_2026_dos_dbc_seguem_a_relacao_dos_anos_anteriores():
    """2025 e 2026 vieram direto dos .dbc (scripts/agg_sih_municipio_dbc.py). Contra a 1ª versão do agregado, que inclui
    AIH de longa permanência, a razão é estável: 0,9895 em 2023, 0,9906 em 2024, 0,9908 em 2025 e 2026."""
    ref = {int(k): v for k, v in perfil["sihsus_internacoes.csv"]["por_ano"].items()}
    s = total("sih")
    assert {2025, 2026} <= set(s.index)
    for ano in (2023, 2024, 2025, 2026):
        assert 0.985 < s[ano] / ref[ano] < 0.995, (ano, s[ano] / ref[ano])


def test_totais_das_fontes_corrigidas():
    assert sum(perfil["tiss_cons_eventos.csv"]["por_ano"].values()) == 70_039_837
    assert perfil["sim_obitos.csv"]["por_ano"]["2024"] == 1_532_015
    sih = mun[mun["base"] == "sih"]
    for uf, ano, esperado in (("14", 2000, 15_623.17), ("16", 2007, 35_505.0)):
        t = sih[(sih["ano"] == ano) & sih["cod"].str.startswith(uf)]
        assert t["valor"].sum() == pytest.approx(esperado, abs=0.01)


def test_series_de_planos():
    tiss = pd.read_csv(D / "series_tiss.csv").set_index("ano")
    assert tiss["eventos"].sum() == 62_229_738
    assert tiss["obitos"].sum() == 784_963
    assert tiss["obitos_sem_gestacao"].sum() == 779_024
    for ano, n in tiss["eventos"].items():
        assert n == perfil["tiss_cons_eventos.csv"]["por_ano"][str(ano)], ano
    sib = pd.read_csv(D / "series_sib.csv").set_index("ano")
    assert sib.loc[2024, "ans"] == 51_409_943
    assert (sib["vinculos_ampliada"] >= sib["vinculos_estrita"]).all()
