#!/usr/bin/env python3
"""Aggiunge una pianta nuova a Planta plantarum, scrivendo ogni dato al posto giusto.

Uso, dalla cartella del progetto:
    python3 strumenti/aggiungi_pianta.py scheda.json

Il file scheda.json ha questa forma (vedi strumenti/scheda-esempio.json):
{
  "it":  {"n","l","f","c","g","luce","acqua","temp","o","car","prop","cur"},
  "en":  {"n","luce","acqua","temp","o","car","prop","cur"},
  "foto": [ {"file": "/percorso/foto1.jpg", "autore": "...", "licenza": "CC BY-SA 4.0", "url": "https://..."},
            {"file": "/percorso/foto2.jpg", ...} ],          # 1 o 2 foto
  "fioritura": [4, 5, 6],                                     # mesi 1-12, facoltativo
  "coppie": [ {"con": "Carpinus betulus", "it": "...", "en": "..."} ]   # nome latino o numero
}

Cosa fa:
  1. controlla che la scheda sia completa e che la pianta non ci sia già;
  2. riduce le foto (lato lungo 800 px) e le salva come img/<numero>a.jpg e b.jpg;
  3. aggiunge la pianta a PIANTE, la traduzione a EN, la fioritura a FIOR,
     le coppie in italiano e in inglese, le foto in foto.txt e le fonti in strumenti/fonti-foto.tsv;
  4. lancia il controllo automatico.
Non pubblica niente: la nuova versione e il push si fanno dopo.
"""
import json
import os
import re
import subprocess
import sys

from PIL import Image

CARTELLA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMPI = ['n', 'l', 'f', 'c', 'g', 'luce', 'acqua', 'temp', 'o', 'car', 'prop', 'cur']
CAMPI_EN = ['n', 'luce', 'acqua', 'temp', 'o', 'car', 'prop', 'cur']
LATO = 800


def p(*x):
    return os.path.join(CARTELLA, *x)


def stop(msg):
    print('✗ ' + msg)
    sys.exit(1)


def compatto(v):
    return json.dumps(v, ensure_ascii=False, separators=(',', ':'))


if len(sys.argv) != 2:
    stop('Uso: python3 strumenti/aggiungi_pianta.py scheda.json')
with open(sys.argv[1], encoding='utf-8') as f:
    sch = json.load(f)

s = open(p('index.html'), encoding='utf-8').read()
dec = json.JSONDecoder()


def trova(prefisso):
    """Restituisce (valore, inizio, fine) del JSON che segue il prefisso (regex)."""
    m = re.search(prefisso, s)
    if not m:
        stop(f'Non trovo {prefisso!r} in index.html')
    v, n = dec.raw_decode(s[m.end():])
    return v, m.end(), m.end() + n


PIANTE, *_ = trova(r'(?:const|var|let) PIANTE\s*=\s*')
EN, *_ = trova(r'(?:const|var|let) EN\s*=\s*')
FIOR, *_ = trova(r'(?:const|var|let) FIOR\s*=\s*')
PAIRS_EN, *_ = trova(r'(?:const|var|let) PAIRS_EN\s*=\s*')
PAIRS_IT, *_ = trova(r"loadPairs\(LANG==='en'\?PAIRS_EN:")
FAMIGLIE, *_ = trova(r'(?:const|var|let) FAMIGLIE\s*=\s*')

# ---------- 1. Controlli prima di toccare qualcosa ----------
it, en = sch.get('it', {}), sch.get('en', {})
for c in CAMPI:
    if not str(it.get(c, '')).strip():
        stop(f'Nella scheda italiana manca «{c}»')
for c in CAMPI_EN:
    if not str(en.get(c, '')).strip():
        stop(f'Nella scheda inglese manca «{c}»')
if it['c'] not in 'AVOF' or len(it['c']) != 1:
    stop('La sezione (c) deve essere A, V, O o F')
lat = it['l'].strip().lower()
for q in PIANTE:
    if q['l'].strip().lower() == lat:
        stop(f'C\'è già: n. {q["id"]} «{q["n"]}» ({q["l"]})')
gruppi = {q['g'] for q in PIANTE if q['c'] == it['c']}
if it['g'] not in gruppi:
    stop(f'Il gruppo «{it["g"]}» non esiste nella sezione {it["c"]}. Gruppi possibili: ' + ', '.join(sorted(gruppi)))
if it['f'] not in FAMIGLIE:
    stop(f'La famiglia {it["f"]} non esiste ancora: va creata prima (scheda, chiave, pattern, albero)')
foto = sch.get('foto', [])
if len(foto) not in (1, 2):
    stop('Servono 1 o 2 foto')
for fo in foto:
    for c in ('file', 'autore', 'licenza', 'url'):
        if not str(fo.get(c, '')).strip():
            stop(f'Una foto non ha «{c}»')
    if not os.path.exists(fo['file']):
        stop(f'Non trovo la foto {fo["file"]}')
mesi = sch.get('fioritura', [])
if any(not isinstance(m, int) or not 1 <= m <= 12 for m in mesi):
    stop('La fioritura va scritta come mesi da 1 a 12')

per_latino = {q['l'].strip().lower(): q['id'] for q in PIANTE}
coppie = []
for cp in sch.get('coppie', []):
    o = cp.get('con')
    oid = o if isinstance(o, int) else per_latino.get(str(o).strip().lower())
    if oid is None or not 0 <= oid < len(PIANTE):
        stop(f'Coppia: non trovo la pianta «{o}»')
    if not cp.get('it', '').strip() or not cp.get('en', '').strip():
        stop(f'Coppia con «{o}»: servono il testo italiano e quello inglese')
    coppie.append((oid, cp['it'].strip(), cp['en'].strip()))

# ---------- 2. Foto ----------
nuovo = len(PIANTE)
nomi = []
for k, fo in zip('ab', foto):
    im = Image.open(fo['file']).convert('RGB')
    r = LATO / max(im.size)
    if r < 1:
        im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    nome = f'{nuovo}{k}.jpg'
    im.save(p('img', nome), quality=85, optimize=True, progressive=True)
    nomi.append(nome)

# ---------- 3. Dati ----------
pianta = {c: it[c].strip() for c in CAMPI}
pianta['id'] = nuovo
pianta['np'] = len(nomi)
PIANTE.append(pianta)
EN[str(nuovo)] = {c: en[c].strip() for c in CAMPI_EN}
if mesi:
    FIOR[str(nuovo)] = sum(1 << (m - 1) for m in set(mesi))
for oid, t_it, t_en in coppie:
    PAIRS_IT.append([oid, nuovo, t_it])
    PAIRS_EN.append([oid, nuovo, t_en])

# riscrive le costanti dalla fine all'inizio, così le posizioni restano valide
sostituzioni = []
for prefisso, val in [(r'(?:const|var|let) PIANTE\s*=\s*', PIANTE), (r'(?:const|var|let) EN\s*=\s*', EN),
                      (r'(?:const|var|let) FIOR\s*=\s*', FIOR), (r'(?:const|var|let) PAIRS_EN\s*=\s*', PAIRS_EN),
                      (r"loadPairs\(LANG==='en'\?PAIRS_EN:", PAIRS_IT)]:
    _, a, b = trova(prefisso)
    sostituzioni.append((a, b, compatto(val)))
for a, b, testo in sorted(sostituzioni, reverse=True):
    s = s[:a] + testo + s[b:]
with open(p('index.html'), 'w', encoding='utf-8') as f:
    f.write(s)

with open(p('foto.txt'), 'a', encoding='utf-8') as f:
    for nome in nomi:
        f.write(nome + '\n')
fonti = p('strumenti', 'fonti-foto.tsv')
nuovo_file = not os.path.exists(fonti)
with open(fonti, 'a', encoding='utf-8') as f:
    if nuovo_file:
        f.write('foto\tpianta\tautore\tlicenza\turl\n')
    for nome, fo in zip(nomi, foto):
        f.write('\t'.join([nome, pianta['l'], fo['autore'], fo['licenza'], fo['url']]) + '\n')

print(f'✓ Aggiunta n. {nuovo} «{pianta["n"]}» ({pianta["l"]}) in {pianta["g"]}, '
      f'{len(nomi)} foto, {len(coppie)} coppie' + (', con fioritura' if mesi else '') + '.\n', flush=True)

# ---------- 4. Controllo ----------
sys.exit(subprocess.run([sys.executable, p('strumenti', 'controlla.py')]).returncode)
