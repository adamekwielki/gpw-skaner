#!/usr/bin/env bash
# Zapis stanu alertów o poziomach (tylko gdy się zmienił).
git config user.name "skaner-bot"; git config user.email "skaner-bot@users.noreply.github.com"
git add docs/poziomy_stan.json 2>/dev/null
git diff --cached --quiet && exit 0
git commit -qm "Alerty poziomów $(date -u +'%H:%M')"
for i in 1 2 3; do git pull --rebase -q -X theirs origin main && git push -q && exit 0; git rebase --abort 2>/dev/null; sleep 4; done
exit 0
