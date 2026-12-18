#!/usr/bin/env bash
# edge-inputs.sh — para cada valor numerico de rotas.tsv (body JSON, query string e segmento numerico do path),
# envia variantes de borda e reprova a validacao que deixa passar valor nao finito ou quebra com 5xx.
#
# Uso:
#   bash edge-inputs.sh
#
# Variaveis de ambiente:
#   BASE_URL      (padrao: http://localhost:5000)
#   ROTAS         (padrao: .refactor-arch/rotas.tsv)
#   SMOKE_HEADER  header de credencial de ADMIN (ex.: "Authorization: Bearer $TOKEN"). Sem ele o guard
#                 responde 401/403 antes da validacao e o caso nao testa nada (conta como FAIL).
#   BOOT_LOG      (opcional) log da app; o script reprova se ganhou linhas "Traceback" durante a rodada.
#   PY            (padrao: python3) interpretador usado so para gerar as variantes.
#
# Rode contra uma instancia com banco DESCARTAVEL: variantes aceitas criam/alteram dados.
#
# Variantes e criterio, por valor numerico:
#   NaN, Infinity, -Infinity (body) / nan, inf, -inf (query)  -> tem que ser 4xx (nao finito nunca e valido;
#                                                                2xx = aceito e gravado; 5xx = quebrou)
#   99999999999999999999 (> 2^63)                             -> nao pode ser 5xx (overflow no banco)
#   2.5 no lugar de inteiro                                   -> nao pode ser 5xx
#   segmento numerico do path: 99999999999999999999           -> nao pode ser 5xx
#   401/403 em qualquer variante                              -> FAIL: guard mascarou o teste
#
# Imprime OK/FAIL por variante e sai com 1 se alguma falhar.

set -u

BASE_URL="${BASE_URL:-http://localhost:5000}"
ROTAS="${ROTAS:-.refactor-arch/rotas.tsv}"
SMOKE_HEADER="${SMOKE_HEADER:-}"
BOOT_LOG="${BOOT_LOG:-}"
PY="${PY:-python3}"

[ -f "$ROTAS" ] || { echo "erro: arquivo de rotas nao encontrado: $ROTAS" >&2; exit 2; }
command -v curl >/dev/null 2>&1 || { echo "erro: curl nao encontrado" >&2; exit 2; }
command -v "$PY" >/dev/null 2>&1 || { echo "erro: $PY nao encontrado (defina PY)" >&2; exit 2; }

extra=()
[ -n "$SMOKE_HEADER" ] && extra=(-H "$SMOKE_HEADER")

tb_antes=0
[ -n "$BOOT_LOG" ] && [ -f "$BOOT_LOG" ] && tb_antes=$(grep -c Traceback "$BOOT_LOG")

# gera: CRITERIO<TAB>METODO<TAB>PATH<TAB>BODY<TAB>DESCRICAO   (CRITERIO = 4xx | no5xx)
casos="$("$PY" -I - "$ROTAS" <<'PYEOF'
import json, re, sys
from urllib.parse import parse_qsl, urlencode

HUGE = 99999999999999999999
NUM = re.compile(r"^-?\d+(\.\d+)?$")

def leaves(node, path=()):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from leaves(v, path + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from leaves(v, path + (i,))
    elif isinstance(node, (int, float)) and not isinstance(node, bool):
        yield path, node

def setp(node, path, value):
    for p in path[:-1]:
        node = node[p]
    node[path[-1]] = value

def out(crit, method, path, body, desc):
    print("\t".join((crit, method, path, body, desc)))

seen = set()
for line in open(sys.argv[1], encoding="utf-8"):
    line = line.rstrip("\n\r")
    if not line or line.startswith("#"):
        continue
    parts = line.split("\t")
    if len(parts) < 2:
        continue
    method, path = parts[0], parts[1]
    body = parts[2] if len(parts) > 2 else "-"
    base, _, query = path.partition("?")

    # segmentos numericos do path
    segs = base.split("/")
    for i, s in enumerate(segs):
        if s.isdigit():
            novo = "/".join(segs[:i] + [str(HUGE)] + segs[i + 1:]) + (("?" + query) if query else "")
            key = (method, novo)
            if key not in seen:
                seen.add(key)
                out("no5xx", method, novo, body, f"path[{i}]={HUGE}")

    # query string
    pares = parse_qsl(query, keep_blank_values=True)
    for i, (k, v) in enumerate(pares):
        if not NUM.match(v):
            continue
        for val, crit in (("nan", "4xx"), ("inf", "4xx"), ("-inf", "4xx"), (str(HUGE), "no5xx"), ("2.5", "no5xx")):
            q = list(pares); q[i] = (k, val)
            novo = base + "?" + urlencode(q)
            key = (method, novo)
            if key not in seen:
                seen.add(key)
                out(crit, method, novo, body, f"?{k}={val}")

    # body JSON
    if body in ("", "-"):
        continue
    try:
        doc = json.loads(body)
    except ValueError:
        continue
    for lp, orig in list(leaves(doc)):
        nome = ".".join(str(p) for p in lp)
        variantes = [(float("nan"), "4xx"), (float("inf"), "4xx"), (float("-inf"), "4xx"), (HUGE, "no5xx")]
        if isinstance(orig, int):
            variantes.append((2.5, "no5xx"))
        for val, crit in variantes:
            d = json.loads(body)
            setp(d, lp, val)
            novo = json.dumps(d, ensure_ascii=False)   # NaN/Infinity saem como literais, de proposito
            key = (method, path, novo)
            if key not in seen:
                seen.add(key)
                out(crit, method, path, novo, f"{nome}={json.dumps(val)}")
PYEOF
)" || { echo "erro: falha ao gerar variantes" >&2; exit 2; }

n=0; fail=0
while IFS=$'\t' read -r crit method path body desc; do
  [ -z "${crit:-}" ] && continue
  n=$((n + 1))
  args=(-s -o /dev/null -w '%{http_code}' -X "$method" "$BASE_URL$path" --max-time 15 ${extra[@]+"${extra[@]}"})
  [ "$body" != "-" ] && args+=(-H 'Content-Type: application/json' --data "$body")
  status=$(curl "${args[@]}")
  case "$status" in
    401|403) res=FAIL; why="guard respondeu antes da validacao (use SMOKE_HEADER de admin)" ;;
    5*|000)  res=FAIL; why="quebrou" ;;
    4*)      res=OK;   why="" ;;
    *)       if [ "$crit" = "4xx" ]; then res=FAIL; why="valor nao finito aceito"; else res=OK; why=""; fi ;;
  esac
  [ "$res" = FAIL ] && fail=$((fail + 1))
  printf '%-4s %-3s %-6s %-40s %s %s\n' "$res" "$status" "$method" "$path" "$desc" "${why:+— $why}"
done <<< "$casos"

if [ -n "$BOOT_LOG" ] && [ -f "$BOOT_LOG" ]; then
  tb_depois=$(grep -c Traceback "$BOOT_LOG")
  if [ "$tb_depois" -gt "$tb_antes" ]; then
    echo "FAIL $((tb_depois - tb_antes)) Traceback(s) novos em $BOOT_LOG"; fail=$((fail + 1))
  fi
fi

echo "---"
echo "variantes: $n | falhas: $fail"
[ "$fail" -eq 0 ]
