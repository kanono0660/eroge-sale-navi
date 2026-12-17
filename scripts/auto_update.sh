#!/bin/zsh
cd "$HOME/Downloads/eroge-sale-site" || exit 1
/usr/bin/env python3 scripts/fetch_sales.py >> update.log 2>&1 || exit 0
git add public/data/sales.json >> update.log 2>&1
if ! git diff --cached --quiet; then
  git commit -m "chore: daily auto-update sales.json" >> update.log 2>&1
  git push >> update.log 2>&1
fi
