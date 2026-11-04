#!/usr/bin/env bash
# Vínculos ativos por município (CD_MUNICIPIO, coluna 17) em cada arquivo sib_ativo_UF.csv. Só leitura.
# Uso: agg_sib_municipio.sh ARQUIVO  -> imprime "municipio;n" (município de 6 dígitos, vazio vira "SEM")
awk -F';' 'NR>1 { m=$17; gsub(/"/,"",m); if (m !~ /^[0-9]+$/) m="SEM"; n[m]++ } END { for (k in n) print k ";" n[k] }' "$1"
