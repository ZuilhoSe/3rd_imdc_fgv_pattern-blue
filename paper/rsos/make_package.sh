#!/usr/bin/env bash
# Monta o pacote de submissão da RSOS: uma pasta plana com o .tex, a classe, o .bst, os logos,
# a bibliografia, as macros e as figuras geradas, compila nessa pasta para conferir e gera o zip.
# Uso (de paper/rsos/): bash make_package.sh   ->  pacote/ e rsos_submission.zip
set -euo pipefail
cd "$(dirname "$0")"
rm -rf pacote rsos_submission.zip
mkdir pacote
cp main_rsos.tex rsos.cls RS.bst *.pdf pacote/ 2>/dev/null
rm -f pacote/main_rsos.pdf
cp ../refs.bib ../generated/*.tex ../generated/fig_*.pdf pacote/
# só as figuras usadas no texto
used=$(grep -o 'fig_[a-z]*\.pdf' main_rsos.tex | sort -u)
for f in pacote/fig_*.pdf; do grep -qx "$(basename "$f")" <<<"$used" || rm "$f"; done
# caminhos planos
sed -i -e 's#\\graphicspath{{../generated/}}#\\graphicspath{{./}}#' \
       -e 's#\\input{../generated/#\\input{#g' \
       -e 's#\\bibliography{../refs}#\\bibliography{refs}#' pacote/main_rsos.tex
cd pacote
pdflatex -interaction=nonstopmode main_rsos >/dev/null 2>&1 || true
bibtex main_rsos >/dev/null 2>&1 || true
pdflatex -interaction=nonstopmode main_rsos >/dev/null 2>&1 || true
pdflatex -interaction=nonstopmode main_rsos >/dev/null 2>&1 || true
if grep -q '^!' main_rsos.log; then echo "ERRO de compilação no pacote"; grep '^!' main_rsos.log; exit 1; fi
rm -f main_rsos.aux main_rsos.blg main_rsos.log main_rsos.out
mv main_rsos.pdf ../rsos_manuscript.pdf
cd ..
zip -qr rsos_submission.zip pacote
echo "ok: rsos_submission.zip ($(ls pacote | wc -l) arquivos) e rsos_manuscript.pdf"
