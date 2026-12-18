#!/usr/bin/env bash
# recommendations.sh — prova, parte por parte, que a Recommendation de cada finding CRITICAL/HIGH
# foi cumprida. Finding so conta como resolvido quando TODAS as partes dele passam.
#
# Uso:
#   bash recommendations.sh [arquivo-tsv]
#   (padrao: .refactor-arch/recomendacoes.tsv; rode a partir da raiz do projeto)
#
# Formato de recomendacoes.tsv (campos separados por TAB, uma linha por PARTE da Recommendation):
#   SEVERIDADE<TAB>FINDING<TAB>PARTE<TAB>VERIFICACAO
#
#   SEVERIDADE   CRITICAL | HIGH
#   FINDING      id do anti-pattern no relatorio. Ex.: AP-04
#   PARTE        a acao, com as palavras da Recommendation. Ex.: migracao no boot re-hasheia senhas legadas
#   VERIFICACAO  comando shell executado a partir da raiz do projeto; exit 0 = parte cumprida.
#                Use rg/grep para presenca/ausencia de codigo e um script em .refactor-arch/checks/
#                quando a parte fala de comportamento ou de dado (migracao, transacao, login).
#                "-" ou vazio = parte sem prova = FAIL.
#
# Linhas vazias e linhas comecando com # sao ignoradas.
#
# Imprime OK/FAIL por parte, o status de cada finding e o placar por severidade.
# Sai com 1 se alguma parte falhar ou se um finding nao tiver nenhuma parte.

set -u

TSV="${1:-.refactor-arch/recomendacoes.tsv}"
TIMEOUT="${CHECK_TIMEOUT:-120}"

if [ ! -f "$TSV" ]; then
  echo "erro: inventario nao encontrado: $TSV" >&2
  exit 2
fi

declare -A partes falhas sev_de
ordem=()
falhou=0
n=0

while IFS=$'\t' read -r sev finding parte verif || [ -n "${sev:-}" ]; do
  sev="${sev%$'\r'}"; finding="${finding:-}"; parte="${parte:-}"; verif="${verif%$'\r'}"
  [ -z "$sev" ] && continue
  case "$sev" in \#*) continue ;; esac
  n=$((n + 1))

  case "$sev" in
    CRITICAL|HIGH) ;;
    *) echo "FAIL  linha $n: severidade invalida '$sev' (use CRITICAL ou HIGH)"; falhou=1; continue ;;
  esac
  if [ -z "$finding" ] || [ -z "$parte" ]; then
    echo "FAIL  linha $n: FINDING e PARTE sao obrigatorios"; falhou=1; continue
  fi

  if [ -z "${partes[$finding]+x}" ]; then
    ordem+=("$finding"); partes[$finding]=0; falhas[$finding]=0; sev_de[$finding]="$sev"
  fi
  partes[$finding]=$((partes[$finding] + 1))

  if [ -z "$verif" ] || [ "$verif" = "-" ]; then
    echo "FAIL  [$sev $finding] $parte  — sem verificacao (parte sem prova nao conta)"
    falhas[$finding]=$((falhas[$finding] + 1)); falhou=1; continue
  fi

  saida="$(timeout "$TIMEOUT" bash -c "$verif" 2>&1 < /dev/null)"
  rc=$?
  if [ $rc -eq 0 ]; then
    echo "OK    [$sev $finding] $parte"
  else
    echo "FAIL  [$sev $finding] $parte  (exit $rc)"
    echo "      \$ $verif"
    printf '%s\n' "$saida" | tail -n 5 | sed 's/^/      | /'
    falhas[$finding]=$((falhas[$finding] + 1)); falhou=1
  fi
done < "$TSV"

if [ ${#ordem[@]} -eq 0 ]; then
  echo "erro: nenhuma parte no inventario" >&2
  exit 2
fi

echo
echo "== Findings =="
declare -A total resolvidos
for f in "${ordem[@]}"; do
  s="${sev_de[$f]}"
  total[$s]=$(( ${total[$s]:-0} + 1 ))
  if [ "${falhas[$f]}" -eq 0 ]; then
    resolvidos[$s]=$(( ${resolvidos[$s]:-0} + 1 ))
    echo "RESOLVIDO      $s $f (${partes[$f]}/${partes[$f]} partes)"
  else
    echo "NAO RESOLVIDO  $s $f ($(( partes[$f] - falhas[$f] ))/${partes[$f]} partes)"
  fi
done

echo
echo "CRITICAL: ${resolvidos[CRITICAL]:-0}/${total[CRITICAL]:-0} | HIGH: ${resolvidos[HIGH]:-0}/${total[HIGH]:-0}"
exit $falhou
