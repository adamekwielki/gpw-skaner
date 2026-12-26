#!/usr/bin/env bash
# Zapis raportu na main (docs/) i świec do wykresów na osobną gałąź „dane” (zawsze 1 commit – repo nie puchnie).
set -u
git config user.name "skaner-bot"; git config user.email "skaner-bot@users.noreply.github.com"
if [ -s docs/dane/lista.json ]; then
  T=$(mktemp -d); cp -r docs/dane "$T/dane"
  ( cd "$T" && git init -q -b dane && git add -A \
    && git -c user.name=skaner-bot -c user.email=skaner-bot@users.noreply.github.com commit -qm "Dane wykresów" \
    && git push -q -f "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" dane ) || echo "dane wykresów: błąd wysyłki"
fi
git add docs/
git commit -qm "Raport $(date -u +'%Y-%m-%d %H:%M')" || { echo "brak zmian"; exit 0; }
for i in 1 2 3; do
  if git pull --rebase -q -X theirs origin main && git push -q; then echo "zapisano"; exit 0; fi
  git rebase --abort 2>/dev/null; sleep 5
done
echo "nie udało się zapisać raportu"; exit 1
