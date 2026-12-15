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
#   DESTINO        ativar | remover            (simbolo de codigo)
#                  dep-usar | dep-remover      (dependencia do manifesto)
#   ARQUIVO_DONO   simbolo: arquivo (relativo ao diretorio-fonte) onde o item vive; "-" se remover
#                  dependencia: manifesto, relativo a raiz do projeto. Ex.: requirements.txt
#   PADRAO_DA_REGRA simbolo: regex ERE do corpo da regra, para achar copias reescritas
#                  com outro nome. Ex.: ==[[:space:]]*ADMIN_ROLE    ("-" se nao se aplica)
#                  dependencia: nome do modulo importado, quando difere do pacote
#                  (python-dotenv -> dotenv); "-" = mesmo nome do pacote
#
# Dependencia e um pacote, nao um simbolo: o nome dela pode aparecer em texto de dado
# (seed, mensagem) sem ser uso. Por isso dep-* olha so o manifesto e as linhas de import.
#
# Linhas vazias e linhas comecando com # sao ignoradas.
#
# Criterios, por item:
#   remover  -> SIMBOLO nao aparece no diretorio-fonte fora de comentario.
#   ativar   -> 1. SIMBOLO e definido em ARQUIVO_DONO e em nenhum outro arquivo
#                  (outra funcao com o mesmo nome = regra reescrita);
#               2. existe pelo menos 1 uso fora da linha de definicao, em arquivo
#                  diferente de ARQUIVO_DONO e fora de comentario (item ligado a
#                  quem deveria usa-lo);
#               3. PADRAO_DA_REGRA casa somente em ARQUIVO_DONO (nenhuma copia inline
#                  ou helper paralelo sobreviveu).
#   dep-remover -> pacote ausente do manifesto e modulo sem nenhum import no fonte.
#   dep-usar    -> pacote presente no manifesto e modulo importado pelo menos 1 vez.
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

# linha de comentario na saida "arquivo:linha:conteudo"
COMMENT_RE='^[^:]+:[0-9]+:[[:space:]]*(#|//|/\*|\*)'

# linha de import do modulo M (python e js/ts) na saida do grep -rn
import_regex() {
  local m P='^[^:]+:[0-9]+:'
  m=$(printf '%s' "$1" | sed 's/[.]/\\./g')
  printf '%s' "${P}[[:space:]]*(import|from)[[:space:]]+${m}([.[:space:]]|$)|require\\([[:space:]]*['\"]${m}(['\"/])|from[[:space:]]+['\"]${m}(['\"/])|${P}[[:space:]]*import[[:space:]]+['\"]${m}['\"]"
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
  uses=$(printf '%s\n' "$hits" | grep -vE "$(def_regex "$sym")" | grep -vE "$COMMENT_RE" | grep -v '^$' || true)
  code_hits=$(printf '%s\n' "$hits" | grep -vE "$COMMENT_RE" | grep -v '^$' || true)

  case "$dest" in
    remover)
      if [ -n "$code_hits" ]; then
        problems+=("marcado remover, mas ainda aparece:")
        problems+=("$code_hits")
      fi
      ;;
    dep-remover|dep-usar)
      module="$pattern"; [ "$module" = "-" ] && module="$sym"
      imports=$(grep "${GREP_OPTS[@]}" -e "(^|[^[:alnum:]_])${module}([^[:alnum:]_]|$)" "$SRC" \
                | grep -E "$(import_regex "$module")" || true)
      listed=""
      if [ "$owner" = "-" ] || [ ! -f "$owner" ]; then
        problems+=("manifesto invalido: $owner (caminho relativo a raiz do projeto)")
      else
        listed=$(grep -nEi "(^|[^[:alnum:]_.@/-])${sym}([^[:alnum:]_.-]|$)" "$owner" || true)
      fi
      if [ "$dest" = "dep-remover" ]; then
        [ -n "$listed" ] && problems+=("marcado dep-remover, mas segue em $owner:" "$listed")
        [ -n "$imports" ] && problems+=("marcado dep-remover, mas '$module' ainda e importado:" "$imports")
      else
        [ -f "$owner" ] && [ -z "$listed" ] && problems+=("marcado dep-usar, mas ausente de $owner")
        [ -z "$imports" ] && problems+=("marcado dep-usar, mas '$module' nao e importado em $SRC")
        external_uses="$imports"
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
      problems+=("DESTINO invalido: '$dest' (use ativar|remover|dep-usar|dep-remover)")
      ;;
  esac

  if [ "${#problems[@]}" -eq 0 ]; then
    if [ "$dest" = "ativar" ] || [ "$dest" = "dep-usar" ]; then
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
