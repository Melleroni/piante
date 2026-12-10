#!/usr/bin/env python3
"""Controllo automatico di Planta plantarum.

Uso, dalla cartella del progetto:
    python3 strumenti/controlla.py

Legge index.html e i file accanto, e verifica che i dati stiano insieme:
schede, foto, traduzioni, famiglie, coppie, versioni e codice JavaScript.
Stampa gli ERRORI (da sistemare prima di pubblicare) e gli AVVISI (da guardare).
Esce con codice 1 se c'è almeno un errore.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

CARTELLA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMPI = ['n', 'l', 'f', 'c', 'g', 'luce', 'acqua', 'temp', 'o', 'car', 'prop', 'cur']
CAMPI_EN = ['n', 'luce', 'acqua', 'temp', 'o', 'car', 'prop', 'cur']
SEZIONI = {'A': 'Casa', 'V': 'Giardino', 'O': 'Campi', 'F': 'Bosco'}

errori, avvisi = [], []


def errore(msg):
    errori.append(msg)


def avviso(msg):
    avvisi.append(msg)


def percorso(*p):
    return os.path.join(CARTELLA, *p)


def leggi(nome):
    with open(percorso(nome), encoding='utf-8') as f:
        return f.read()


s = leggi('index.html')
dec = json.JSONDecoder()


def costante(nome):
    """Legge una costante JSON scritta come `const NOME=...` dentro index.html."""
    m = re.search(r'(?:const|var|let) ' + nome + r'\s*=\s*', s)
    if not m:
        errore(f'Non trovo la costante {nome} in index.html')
        return None
    try:
        return dec.raw_decode(s[m.end():])[0]
    except ValueError as e:
        errore(f'La costante {nome} non è JSON valido: {e}')
        return None


def oggetto_che_contiene(chiave):
    """Trova il dizionario JSON che contiene la coppia `chiave` (es. '"Legumi":"Legumes"')."""
    i = s.find(chiave)
    j = i
    while i >= 0 and j > 0:
        j = s.rfind('{', 0, j)
        try:
            v, fine = dec.raw_decode(s[j:])
            if j + fine > i:
                return v
        except ValueError:
            pass
    return None


def nome(p):
    return f"n. {p.get('id')} «{p.get('n', '?')}»"


# ---------- 1. Schede delle piante ----------
PIANTE = costante('PIANTE') or []
ids = set()
latini = {}
for i, p in enumerate(PIANTE):
    if p.get('id') != i:
        errore(f'{nome(p)}: il numero (id) dovrebbe essere {i}, cioè la posizione nella lista')
    if p.get('id') in ids:
        errore(f'{nome(p)}: numero (id) ripetuto')
    ids.add(p.get('id'))
    for c in CAMPI:
        if not isinstance(p.get(c), str) or not p.get(c).strip():
            errore(f'{nome(p)}: manca il campo «{c}»')
    if p.get('c') not in SEZIONI:
        errore(f'{nome(p)}: sezione «{p.get("c")}» sconosciuta (va bene solo A, V, O, F)')
    if p.get('np') not in (1, 2):
        errore(f'{nome(p)}: numero di foto (np) deve essere 1 o 2, è {p.get("np")}')
    lat = (p.get('l') or '').strip().lower()
    if lat in latini:
        avviso(f'{nome(p)}: stesso nome latino di n. {latini[lat]} ({p.get("l")})')
    latini[lat] = p.get('id')

# ---------- 2. Foto ----------
foto_txt = [r.strip() for r in leggi('foto.txt').splitlines() if r.strip()]
elenco = set(foto_txt)
if len(elenco) != len(foto_txt):
    avviso('foto.txt contiene righe ripetute')
attese = set()
for p in PIANTE:
    for k in ('a', 'b')[:p.get('np', 1)]:
        f = f"{p['id']}{k}.jpg"
        attese.add(f)
        if not os.path.exists(percorso('img', f)):
            errore(f'{nome(p)}: manca la foto img/{f}')
        if f not in elenco:
            errore(f'{nome(p)}: la foto {f} non è in foto.txt (offline non ci sarebbe)')
for f in foto_txt:
    if not os.path.exists(percorso('img', f)):
        errore(f'foto.txt cita img/{f}, ma il file non esiste')
for f in os.listdir(percorso('img')):
    if f.endswith('.jpg') and f not in attese:
        avviso(f'img/{f} non è usata da nessuna pianta')

# ---------- 3. Traduzione inglese ----------
EN = costante('EN') or {}
for p in PIANTE:
    e = EN.get(str(p['id']))
    if not e:
        errore(f'{nome(p)}: manca la traduzione inglese')
        continue
    for c in CAMPI_EN:
        if not isinstance(e.get(c), str) or not e.get(c).strip():
            errore(f'{nome(p)}: nella traduzione inglese manca «{c}»')
for k in EN:
    if not k.isdigit() or int(k) not in ids:
        errore(f'Traduzione inglese per la pianta n. {k}, che non esiste')

GRUPPI_EN = oggetto_che_contiene('"Legumi":"Legumes"') or {}
for g in sorted({p['g'] for p in PIANTE}):
    if g not in GRUPPI_EN:
        avviso(f'Il gruppo «{g}» non ha la traduzione inglese')

# ---------- 4. Famiglie ----------
FAMIGLIE = costante('FAMIGLIE') or {}
CHIAVE = costante('CHIAVE') or {}
PATTERN = costante('PATTERN') or {}
ALBERO = costante('ALBERO') or []
in_albero = set()
for gruppo in ALBERO:
    for ordine in gruppo[2]:
        in_albero.update(ordine[1])
for fam in sorted({p['f'] for p in PIANTE}):
    chi = [p['n'] for p in PIANTE if p['f'] == fam][:3]
    if fam not in FAMIGLIE:
        errore(f'La famiglia {fam} (di {", ".join(chi)}) non ha la scheda famiglia')
    else:
        for c in ('n', 'd', 'r', 'c', 'ed', 'er', 'ec'):
            if not FAMIGLIE[fam].get(c):
                errore(f'Scheda famiglia {fam}: manca «{c}»')
    if fam not in CHIAVE:
        avviso(f'La famiglia {fam} non è in «Trova per caratteri»')
    if fam not in PATTERN.get('p', {}):
        avviso(f'La famiglia {fam} non ha il pattern del fiore')
    else:
        # PATTERN['en'] è un dizionario di frasi: ogni frase del pattern deve avere la sua traduzione
        for frase in PATTERN['p'][fam]:
            if frase and not re.fullmatch(r'[\d\s\-–]+', frase) and frase not in PATTERN.get('en', {}):
                avviso(f'Pattern del fiore di {fam}: «{frase}» non ha la traduzione inglese')
    if fam not in in_albero:
        avviso(f'La famiglia {fam} non è nell\'Albero delle famiglie')

# ---------- 5. Coppie «si confonde con» ----------
PAIRS_EN = costante('PAIRS_EN') or []
m = re.search(r"loadPairs\(LANG==='en'\?PAIRS_EN:", s)
PAIRS_IT = dec.raw_decode(s[m.end():])[0] if m else []
if not m:
    errore('Non trovo le coppie in italiano (loadPairs)')


def coppie(lista, lingua):
    out = set()
    for c in lista:
        a, b = c[0], c[1]
        for x in (a, b):
            if x not in ids:
                errore(f'Coppia {lingua} {a}-{b}: la pianta n. {x} non esiste')
        if a == b:
            errore(f'Coppia {lingua} {a}-{b}: una pianta con sé stessa')
        if not (len(c) > 2 and isinstance(c[2], str) and c[2].strip()):
            errore(f'Coppia {lingua} {a}-{b}: manca la spiegazione')
        k = tuple(sorted((a, b)))
        if k in out:
            avviso(f'Coppia {lingua} {a}-{b} ripetuta')
        out.add(k)
    return out


it, en = coppie(PAIRS_IT, 'italiana'), coppie(PAIRS_EN, 'inglese')
for a, b in sorted(it - en):
    errore(f'La coppia {a}-{b} ha il testo italiano ma non quello inglese')
for a, b in sorted(en - it):
    errore(f'La coppia {a}-{b} ha il testo inglese ma non quello italiano')

# ---------- 6. Fioriture e foto «Da vicino» ----------
FIOR = costante('FIOR') or {}
for k, v in FIOR.items():
    if not k.isdigit() or int(k) not in ids:
        errore(f'Fioritura per la pianta n. {k}, che non esiste')
    elif not isinstance(v, int) or not 0 < v < 4096:
        errore(f'Fioritura della pianta n. {k}: valore {v} non valido')

ORGANI = costante('ORGANI') or {}
for k, lista in ORGANI.items():
    if not k.isdigit() or int(k) not in ids:
        errore(f'Foto «Da vicino» per la pianta n. {k}, che non esiste')
    for voce in lista:
        if len(voce) != 5 or not all(voce):
            errore(f'Foto «Da vicino» della pianta n. {k}: dati incompleti {voce[:2]}')
            continue
        f = voce[1]
        if not os.path.exists(percorso('img', 'org', f)):
            errore(f'Manca la foto img/org/{f}')
        if 'org/' + f not in elenco:
            errore(f'La foto org/{f} non è in foto.txt')

# ---------- 7. Versioni ----------
v_sw = re.search(r"VERSIONE = '([^']+)'", leggi('sw.js'))
v_meta = re.search(r'<meta name="versione" content="([^"]+)"', s)
v_txt = leggi('versione.txt').strip()
v = {'sw.js': v_sw and v_sw.group(1), 'index.html': v_meta and v_meta.group(1), 'versione.txt': v_txt}
if len(set(v.values())) != 1:
    errore('Le versioni non coincidono: ' + ', '.join(f'{k} = {x}' for k, x in v.items()))

# ---------- 8. File citati da app, service worker e manifest ----------
citati = set(re.findall(r'href="(icone/[^"]+)"', s))
citati.update(re.findall(r"'(icone/[^']+)'", leggi('sw.js')))
citati.update(x['src'] for x in json.loads(leggi('manifest.webmanifest')).get('icons', []))
for f in sorted(citati):
    if not os.path.exists(percorso(f)):
        errore(f'Il file {f} è citato ma non esiste')

# ---------- 9. Codice JavaScript ----------
script = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', s, re.S)
try:
    for n, codice in enumerate(script, 1):
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as t:
            t.write(codice)
        r = subprocess.run(['node', '--check', t.name], capture_output=True, text=True)
        os.unlink(t.name)
        if r.returncode:
            righe = r.stderr.strip().splitlines() or ['?']
            dove = re.search(r':(\d+)$', righe[0])
            msg = next((x for x in righe if 'Error' in x), righe[-1])
            errore(f'Errore nel codice, blocco <script> n. {n}' + (f', riga {dove.group(1)}' if dove else '') + f': {msg}')
except FileNotFoundError:
    avviso('Node non è installato: non ho potuto controllare la sintassi del JavaScript')

# ---------- Risultato ----------
conta = {k: sum(p['c'] == k for p in PIANTE) for k in SEZIONI}
print(f'Planta plantarum, {v_txt}: {len(PIANTE)} piante (' +
      ', '.join(f'{SEZIONI[k]} {n}' for k, n in conta.items()) +
      f'), {len(FAMIGLIE)} famiglie, {len(it)} coppie, {len(elenco)} foto.')
if avvisi:
    print(f'\nAVVISI ({len(avvisi)}): da guardare, non bloccano la pubblicazione')
    for a in avvisi:
        print('  · ' + a)
if errori:
    print(f'\nERRORI ({len(errori)}): da sistemare prima di pubblicare')
    for e in errori:
        print('  ✗ ' + e)
    sys.exit(1)
print('\n✓ Nessun errore.')
