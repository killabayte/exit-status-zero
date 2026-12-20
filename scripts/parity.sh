#!/bin/sh
# A correctness test. The two runtimes receive exactly the same Git objects.
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
repo="$work/project"
git init -q -b main "$repo"
git -C "$repo" config user.name "ESZ fixture"
git -C "$repo" config user.email "fixture@localhost"
commit() {
  git -C "$repo" add -- value test.sh
  git -C "$repo" -c core.hooksPath=/dev/null commit --no-gpg-sign -qm "$1"
  git -C "$repo" rev-parse HEAD
}
printf 'test "$(cat value)" = fixed\n' > "$repo/test.sh"
echo old > "$repo/value"
base=$(commit "initial")
echo partial > "$repo/value"
bad=$(commit "first")
echo fixed > "$repo/value"
good=$(commit "second")
cat > "$work/task.json" <<'JSON'
{"issue":"TEST-1","title":"Update value","criteria":["The file contains fixed"],"budgetCents":50,"check":["sh","test.sh"]}
JSON

unset ESZ_DATABASE_URL
esz() {
  if [ "$engine" = go ]; then
    ESZ_DATABASE_URL="${ESZ_TEST_DATABASE_URL:-}" ./bin/esz "$@"
  else
    node esz.ts "$@"
  fi
}
for engine in ts go; do
  export ESZ_DB="$work/$engine.db"
  create=new
  if [ "$engine" = go ]; then create=run; fi
  esz "$create" "$repo" "$work/task.json" "$base" > "$work/run.json"
  id=$(jq -er .id "$work/run.json")
  esz submit "$id" 1 "$bad" builder 12 > /dev/null
  printf '{"id":"%s","attempt":1,"head":"%s","actor":"qa","cents":4,"verdict":"pass","summary":"incomplete","findings":[{"severity":"major","message":"wrong value"}]}\n' "$id" "$bad" > "$work/review.json"
  status=0
  esz review "$id" "$work/review.json" > "$work/first.json" || status=$?
  test "$status" -eq 2
  jq -e '.phase=="blocked"' "$work/first.json" > /dev/null
  esz retry "$id" 1 correct > /dev/null
  esz submit "$id" 2 "$good" builder 12 > /dev/null
  if esz review "$id" "$work/review.json" > /dev/null 2>&1; then exit 1; fi
  printf '{"id":"%s","attempt":2,"head":"%s","actor":"qa","cents":4,"verdict":"pass","summary":"fixed","findings":[]}\n' "$id" "$good" > "$work/review.json"
  esz review "$id" "$work/review.json" > /dev/null
  esz check "$id" 2 "$good" > /dev/null
  esz approve "$id" 2 "$good" operator > /dev/null
  esz deliver "$id" 2 "$good" "$work/$engine" > /dev/null
  esz history "$id" > "$work/events"
  jq -e 'any(.[]; .kind=="stale") and (last.run.phase=="approved")' "$work/events" > /dev/null
  jq -e --arg head "$good" '.spent==32 and .held==0 and .ci==0 and .head==$head and .attempt==2' "$work/$engine/manifest.json" > /dev/null
  jq -S 'del(.run)' "$work/$engine/manifest.json" > "$work/$engine.json"
done
diff -u "$work/ts.json" "$work/go.json"
cmp "$work/ts/source.tar" "$work/go/source.tar"
echo 'Go and TypeScript agree on cost, revision, review, approval and source archive.'
