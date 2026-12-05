#!/usr/bin/env bash
set -euo pipefail

base_url="${BASE_URL:-http://127.0.0.1:8080}"

get_list() {
    curl -fsS -X POST "$base_url/api/filter/$1" \
        -H 'Content-Type: application/json' -d '{}'
}

before=$(get_list recipe)
rows=$(get_list recipe_row)

# Берём код муки из списка строк
flour_code=$(jq -er \
    'first(.[] | select(.name == "Мука пшеничная") | .nomenclature_code)' \
    <<< "$rows")
removed_ids=$(jq -c --arg code "$flour_code" \
    '[.[] | select(.nomenclature_code == $code) | .unique_code]' \
    <<< "$rows")

printf 'Рецепты до удаления\n'
jq '.[] | {name, items}' <<< "$before"

printf '\nУдаляем муку\n'
curl -fsS -X DELETE "$base_url/api/entity/nomenclature_model/$flour_code"

after=$(get_list recipe)
printf '\n\nРецепты после удаления\n'
jq '.[] | {name, items}' <<< "$after"

jq -e --argjson before "$before" --argjson removed "$removed_ids" '
    ($before | map({unique_code, items: (.items - $removed)}) | sort_by(.unique_code))
    == (map({unique_code, items}) | sort_by(.unique_code))
' <<< "$after" >/dev/null

printf '\nМука удалена из рецептов.\n'
