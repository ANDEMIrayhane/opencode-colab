"""Génère les visuels de documentation avec la charte sombre de l'application.

Script de documentation : il n'est pas embarqué dans l'exe Windows.
Usage : python3 docs/_capturer_ui.py
Aucun secret réel n'est utilisé.
"""
import pathlib
from PIL import Image, ImageDraw, ImageFont

SORTIE = pathlib.Path(__file__).resolve().parent
W, H = 1100, 790
BG, PANEL, PANEL_2 = '#0b0c0e', '#121417', '#171a1e'
LINE, TEXT, MUTED = '#2a2e35', '#f7f8f8', '#9ca3af'
ACCENT, GREEN, AMBER, RED = '#5e6ad2', '#3ecf8e', '#fbbf24', '#f87171'
MONO, SANS = 'Consolas', 'Segoe UI'


def font(sz, bold=False):
    base = 'DejaVuSansMono' if sz and MONO and bold is None else None
    name = 'DejaVuSansMono' if MONO and False else 'DejaVuSans'
    suffix = '-Bold' if bold else ''
    for p in (f'/usr/share/fonts/truetype/dejavu/{name}{suffix}.ttf',
              f'/usr/share/fonts/truetype/dejavu/{name}.ttf'):
        if pathlib.Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def mono(sz, bold=False):
    name = 'DejaVuSansMono' + ('-Bold' if bold else '')
    for p in (f'/usr/share/fonts/truetype/{name}.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'):
        if pathlib.Path(p).exists():
            return ImageFont.truetype(p, sz)
    return font(sz, bold)


def panel(d, box, fill=PANEL, radius=10):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=LINE, width=1)


def label(d, xy, txt, sz=13, col=MUTED, bold=False, is_mono=False):
    f = mono(sz, bold) if is_mono else font(sz, bold)
    d.text(xy, txt, font=f, fill=col)


def field(d, label_txt, y, value, secret=False, active=False, x=210, w=850):
    label(d, (34, y + 8), label_txt, 13, MUTED)
    box = (x, y, x + w, y + 36)
    d.rounded_rectangle(box, radius=6, fill=PANEL_2,
                        outline=ACCENT if active else LINE,
                        width=2 if active else 1)
    txt = '•' * 18 if secret else value
    label(d, (x + 12, y + 8), txt, 13, TEXT if not secret else MUTED,
          is_mono=True)


def bouton(d, box, txt, kind='secondary'):
    fill = ACCENT if kind == 'primary' else PANEL_2
    col = '#ffffff' if kind == 'primary' else TEXT
    d.rounded_rectangle(box, radius=6, fill=fill,
                        outline=None if kind == 'primary' else LINE, width=1)
    f = font(13, kind == 'primary')
    bb = d.textbbox((0, 0), txt, font=f)
    d.text(((box[0] + box[2] - bb[2] + bb[0]) // 2,
            (box[1] + box[3] - bb[3] + bb[1]) // 2), txt, font=f, fill=col)


def entete(d, titre, sous, etape):
    panel(d, (28, 24, 1072, 82))
    d.ellipse((48, 47, 60, 59), fill=GREEN if etape == '4 / 4' else AMBER)
    label(d, (74, 38), titre, 18, TEXT, True)
    label(d, (74, 62), sous, 11, MUTED)
    label(d, (990, 46), etape, 12, GREEN if etape == '4 / 4' else MUTED,
          is_mono=True)


def journal(d, lignes, y=520, h=210):
    panel(d, (28, y, 1072, y + h), BG, 8)
    label(d, (44, y + 12), 'JOURNAL', 11, MUTED, True)
    label(d, (962, y + 12), 'prêt' if lignes else '', 11, GREEN, is_mono=True)
    for i, (niv, msg) in enumerate(lignes):
        col = {'OK': GREEN, 'INFO': AMBER, 'ERREUR': RED}[niv]
        yy = y + 42 + i * 27
        label(d, (44, yy), f'[{niv:<5}]', 12, col, is_mono=True)
        label(d, (130, yy), msg, 12, '#b4b8bf', is_mono=True)


def pied(d, statut, detail):
    label(d, (44, 758), statut, 12, GREEN if statut == 'OK' else AMBER,
          is_mono=True)
    label(d, (100, 758), detail, 11, MUTED, is_mono=True)
    label(d, (780, 758), 'Ctrl+Entrée : démarrer  ·  Échap : quitter', 11,
          MUTED, is_mono=True)


def nouvelle(nom):
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    return im, d, SORTIE / nom


def interface(d, url='', etape='3 / 4'):
    entete(d, '◆  CLIENT OPENCODE  /  COLAB',
           'Instrument de travail — un seul bouton pour préparer Colab et connecter le client',
           etape)

    panel(d, (28, 96, 1072, 240))
    label(d, (44, 108), 'CONNEXION', 11, MUTED, True)
    label(d, (990, 108), '4 étapes', 11, MUTED, is_mono=True)
    field(d, 'Notebook Colab', 134,
          'https://colab.research.google.com/drive/1AbCdEf…')
    field(d, 'URL publique ngrok', 180,
          url or 'détectée automatiquement après le démarrage',
          active=bool(url))
    field(d, 'Mot de passe OpenCode', 226, '', secret=True)

    panel(d, (28, 252, 1072, 390))
    label(d, (44, 264), 'COFFRE WINDOWS', 11, MUTED, True)
    label(d, (940, 264), 'mémorisés en permanence', 11, MUTED)
    field(d, 'PAT GitHub', 290, '', secret=True)
    field(d, 'Token ngrok', 336, '', secret=True)
    d.rectangle((212, 371, 226, 385), outline=ACCENT, width=2)
    label(d, (240, 369), 'Mémoriser aussi le mot de passe OpenCode', 12, MUTED)

    bouton(d, (28, 406, 220, 444), 'Enregistrer les favoris')
    bouton(d, (232, 406, 410, 444), 'Copier la cellule')
    bouton(d, (422, 406, 610, 444), 'Connecter seulement')
    bouton(d, (622, 406, 1072, 444), '▶  Démarrer Colab + client', 'primary')

    url_affichee = url or '(non détectée)'
    journal(d, [
        ('INFO', 'Interface prête. PAT et token ngrok lus depuis le coffre Windows.'),
    ])


# 1 —_interface au repos
im, d, p = nouvelle('01-interface-principale.png')
interface(d)
pied(d, 'INFO', 'En attente d’une action.')
im.save(p)
print(p)

# 2 — après démarrage
url = 'https://bottle-dole-datebook.ngrok-free.dev'
im, d, p = nouvelle('02-apres-demarrage.png')
interface(d, url=url, etape='4 / 4')
journal(d, [
    ('INFO', 'Ouverture du notebook Colab…'),
    ('OK', 'Secrets injectés dans la cellule (jamais affichés).'),
    ('OK', 'Serveur OpenCode lancé sur 0.0.0.0:4096'),
    ('OK', 'Tunnel actif : ' + url),
    ('OK', 'Client connecté à ' + url),
])
pied(d, 'OK', 'Colab prêt : ' + url)
im.save(p)
print(p)

# 3 — cellule Colab
im, d, p = nouvelle('03-cellule-colab.png')
entete(d, 'COLAB  /  CELLULE UNIQUE',
       'Installation → GitHub → ngrok → serveur → tunnel → URL — secrets injectés, jamais affichés',
       'OK')
panel(d, (28, 96, 1072, 730), PANEL_2)
code = [
    "# 0) CLI OpenCode — installer seulement si absent ou version différente",
    "r = run('opencode', '--version')",
    "v = r.stdout.strip().splitlines()[-1] if r.returncode == 0 else None",
    "if not v or VERSION not in v:",
    "    run('npm', 'install', '-g', f'@opencode/cli@{VERSION}').check_returncode()",
    "",
    "# 1) GitHub — re-login seulement si nécessaire",
    "if run('gh', 'auth', 'status').returncode != 0:",
    "    run('gh', 'auth', 'login', '--with-token', input=PAT + '\\n')",
    "",
    "# 2) ngrok — configuration reconstruite à chaque runtime",
    "NGROK_CFG.write_text(...authtoken...)",
    "",
    "# 3) SERVEUR d'abord — 4) TUNNEL ensuite",
    "if not port_open(4096): lancer('opencode', 'opencode serve ...')",
    "if not port_open(4040): lancer('ngrok', 'ngrok start opencode')",
    "",
    "# 5) URL publique",
    "print('URL du client =', url)",
]
for i, ligne in enumerate(code):
    label(d, (48, 118 + i * 31), ligne, 13, '#d4d4d8', is_mono=True)
label(d, (48, 118 + len(code) * 31 + 12),
      '[boot] opencode 2.4.2 déjà présent', 14, GREEN, True, True)
label(d, (48, 118 + len(code) * 31 + 46),
      'URL du client = https://bottle-dole-datebook.ngrok-free.dev',
      14, GREEN, True, True)
label(d, (48, 118 + len(code) * 31 + 80),
      'Mot de passe = même valeur que OPENCODE_PASSWORD (jamais affiché)',
      12, MUTED, is_mono=True)
im.save(p)
print(p)

# 4 — repli manuel
im, d, p = nouvelle('04-repli-manuel.png')
entete(d, 'REPLI MANUEL  /  « COPIER LA CELLULE »',
       'Si le pilotage navigateur échoue : DOM Colab modifié ou challenge Google',
       'MANUEL')
panel(d, (28, 96, 1072, 500))
etapes = [
    '1. Clique sur « Copier la cellule » dans l’interface Windows.',
    '2. Dans Colab, colle la cellule dans la première cellule.',
    '3. Exécute avec Shift+Enter.',
    '4. Copie l’URL affichée « URL du client = … » dans le champ',
    '   « URL publique ngrok », puis clique sur « Connecter seulement ».',
]
for i, t in enumerate(etapes):
    label(d, (60, 130 + i * 52), t, 16, TEXT)
d.rounded_rectangle((60, 412, 1040, 472), radius=8,
                    fill='#2a2410', outline='#7c6418', width=1)
label(d, (80, 432),
      'Le mot de passe n’apparaît jamais dans la sortie Colab. Seule l’URL est affichée.',
      14, AMBER, True)
journal(d, [
    ('INFO', 'Mode manuel disponible en permanence.'),
    ('OK', 'Aucun secret réel n’est écrit dans les images ou les tests.'),
], y=520, h=140)
im.save(p)
print(p)
