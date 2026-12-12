#!/usr/bin/env bash
# compare.sh — compara os .status de duas saidas do smoke.sh, rota a rota.
#
# Uso:
#   bash compare.sh <dir-baseline> <dir-depois>
#
# Imprime uma linha por divergencia:
#   DIFF NNN-METODO-slug: <status baseline> -> <status depois>
# e, no fim, o total. Sai com 0 quando nao ha divergencia e 1 quando ha.
#
# Rota presente no baseline e ausente em <dir-depois> aparece como "-> MISSING".
# (Substitui `diff -r ... --include='*.status'`: o GNU diff nao tem --include.)

set -u

A="${1:-}"
B="${2:-}"

if [ -z "$A" ] || [ -z "$B" ]; then
  echo "uso: bash compare.sh <dir-baseline> <dir-depois>" >&2
  exit 2
fi

for d in "$A" "$B"; do
  if [ ! -d "$d" ]; then
    echo "erro: diretorio nao encontrado: $d" >&2
    exit 2
  fi
done

total=0
diverge=0

for f in "$A"/*.status; do
  [ -e "$f" ] || continue
  total=$((total + 1))
  name=$(basename "$f" .status)
  a=$(cat "$f")
  if [ -f "$B/$name.status" ]; then
    b=$(cat "$B/$name.status")
  else
    b="MISSING"
  fi
  if [ "$a" != "$b" ]; then
    diverge=$((diverge + 1))
    echo "DIFF $name: $a -> $b"
  fi
done

echo "---"
echo "rotas: $total | iguais: $((total - diverge)) | divergentes: $diverge"

[ "$diverge" -eq 0 ]
