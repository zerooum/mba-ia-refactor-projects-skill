#!/usr/bin/env bash
# dead-items.sh — prova que cada item morto do finding AP-14 foi ligado ou removido.
#
# Uso:
#   bash dead-items.sh [arquivo-tsv] [diretorio-fonte]
#   (padrao: .refactor-arch/itens-mortos.tsv  src)
#
# Formato de itens-mortos.tsv (campos separados por TAB, uma linha por item listado no AP-14):
#   SIMBOLO<TAB>DESTINO<TAB>ARQUIVO_DONO<TAB>PADRAO_DA_REGRA
#
#   SIMBOLO        nome exato (funcao, metodo, classe, constante). Ex.: is_admin
#   DESTINO        ativar | remover
#   ARQUIVO_DONO   arquivo (relativo ao diretorio-fonte) onde o item vive; "-" se remover
#   PADRAO_DA_REGRA regex ERE do corpo da regra, para achar copias reescritas
#                  com outro nome. Ex.: ==[[:space:]]*ADMIN_ROLE    ("-" se nao se aplica)
#
# Linhas vazias e linhas comecando com # sao ignoradas.
#
# Criterios, por item:
#   remover  -> SIMBOLO nao aparece em lugar nenhum do diretorio-fonte.
#   ativar   -> 1. SIMBOLO e definido em ARQUIVO_DONO e em nenhum outro arquivo
#                  (outra funcao com o mesmo nome = regra reescrita);
#               2. existe pelo menos 1 uso fora da linha de definicao, em arquivo
#                  diferente de ARQUIVO_DONO (item ligado a quem deveria usa-lo);
#               3. PADRAO_DA_REGRA casa somente em ARQUIVO_DONO (nenhuma copia inline
#                  ou helper paralelo sobreviveu).
#
# Imprime FAIL/OK por item e sai com 1 se algum item falhar.

set -u

TSV="${1:-.refactor-arch/itens-mortos.tsv}"
SRC="${2:-src}"

if [ ! -f "$TSV" ]; then
  echo "erro: inventario nao encontrado: $TSV" >&2
  exit 2
fi
if [ ! -d "$SRC" ]; then
  echo "erro: diretorio-fonte nao encontrado: $SRC" >&2
  exit 2
fi

GREP_OPTS=(-rnE --exclude-dir=node_modules --exclude-dir=__pycache__ --exclude-dir=.git
           --exclude-dir=dist --exclude-dir=build --exclude='*.pyc' --exclude='*.map')

# linha de definicao do simbolo S (python, js/ts, constante), aplicada a saida
# "arquivo:linha:conteudo" do grep -rn — por isso o inicio de linha e P="^arquivo:linha:"
def_regex() {
  local s="$1" P='^[^:]+:[0-9]+:'
  printf '%s' "(^|[^[:alnum:]_.])(def|function|class|const|let|var)[[:space:]]+${s}\\b|${P}[[:space:]]*(async[[:space:]]+)?(static[[:space:]]+)?${s}[[:space:]]*\\([^)]*\\)[[:space:]]*\\{|${P}[[:space:]]*${s}[[:space:]]*(:[^=]*)?=[^=]|${P}[[:space:]]*(exports\\.)?${s}[[:space:]]*:[[:space:]]*(async[[:space:]]+)?(function|\\()"
}

fail=0
total=0

while IFS=$'\t' read -r sym dest owner pattern || [ -n "${sym:-}" ]; do
  case "${sym:-}" in ''|'#'*) continue ;; esac
  total=$((total + 1))
  dest="${dest:-}"; owner="${owner:--}"; pattern="${pattern:--}"
  problems=()

  word="(^|[^[:alnum:]_])${sym}([^[:alnum:]_]|$)"
  hits=$(grep "${GREP_OPTS[@]}" "$word" "$SRC" || true)
  defs=$(printf '%s\n' "$hits" | grep -E "$(def_regex "$sym")" || true)
  uses=$(printf '%s\n' "$hits" | grep -vE "$(def_regex "$sym")" | grep -v '^$' || true)

  case "$dest" in
    remover)
      if [ -n "$hits" ]; then
        problems+=("marcado remover, mas ainda aparece:")
        problems+=("$hits")
      fi
      ;;
    ativar)
      owner_path="$SRC/$owner"
      if [ "$owner" = "-" ] || [ ! -f "$owner_path" ]; then
        problems+=("ARQUIVO_DONO invalido: $owner")
      else
        own_defs=$(printf '%s\n' "$defs" | grep -F "$owner_path:" || true)
        other_defs=$(printf '%s\n' "$defs" | grep -v '^$' | grep -vF "$owner_path:" || true)
        external_uses=$(printf '%s\n' "$uses" | grep -v '^$' | grep -vF "$owner_path:" || true)
        if [ -z "$own_defs" ]; then
          problems+=("definicao nao encontrada em $owner")
        fi
        if [ -n "$other_defs" ]; then
          problems+=("regra reescrita: '$sym' redefinido fora de $owner:")
          problems+=("$other_defs")
        fi
        if [ -z "$external_uses" ]; then
          problems+=("ativado sem consumidor: nenhum uso de '$sym' fora de $owner")
        fi
        if [ "$pattern" != "-" ]; then
          copies=$(grep "${GREP_OPTS[@]}" "$pattern" "$SRC" | grep -vF "$owner_path:" || true)
          if [ -n "$copies" ]; then
            problems+=("copia da regra fora de $owner (padrao: $pattern):")
            problems+=("$copies")
          fi
        fi
      fi
      ;;
    *)
      problems+=("DESTINO invalido: '$dest' (use ativar|remover)")
      ;;
  esac

  if [ "${#problems[@]}" -eq 0 ]; then
    if [ "$dest" = "ativar" ]; then
      n=$(printf '%s\n' "$external_uses" | grep -c . || true)
      echo "OK   $sym ($dest) — $n uso(s) fora de $owner"
    else
      echo "OK   $sym ($dest)"
    fi
  else
    fail=$((fail + 1))
    echo "FAIL $sym ($dest)"
    for p in "${problems[@]}"; do
      printf '%s\n' "$p" | sed 's/^/       /'
    done
  fi
done < "$TSV"

echo "---"
echo "itens: $total | ok: $((total - fail)) | falhas: $fail"

[ "$fail" -eq 0 ]
