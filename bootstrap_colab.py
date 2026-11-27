# Cellule Colab unique — à coller dans la première cellule du notebook.
# Le client Windows remplace les placeholders ; sinon les Secrets Colab sont lus.
import json, os, shutil, socket, subprocess, threading, time, urllib.request
from pathlib import Path

try:
    from google.colab import output
except Exception:                      # repli hors Colab, pour tests locaux
    class output:
        @staticmethod
        def eval_js(_):
            pass

ROOT = Path('/content')
VERSION = '2.4.2'

PAT = "__GH_PAT__"
NTK = "__NGROK_TOKEN__"
PWD = "__OPENCODE_PASSWORD__"

if PAT.startswith("__") or NTK.startswith("__") or PWD.startswith("__"):
    from google.colab import userdata
    PAT = userdata.get('GH_PAT') if PAT.startswith("__") else PAT
    NTK = userdata.get('NGROK_AUTHTOKEN') if NTK.startswith("__") else NTK
    PWD = userdata.get('OPENCODE_PASSWORD') if PWD.startswith("__") else PWD

assert PAT and NTK and PWD, "Secrets manquants : GH_PAT, NGROK_AUTHTOKEN, OPENCODE_PASSWORD"

os.environ['GH_CONFIG_DIR'] = str(ROOT / '.config/gh-marketplace-session')
os.environ['OPENCODE_PASSWORD'] = PWD   # hérité par `opencode serve`


def run(*args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, check=False, **kwargs)


def port_open(port, host='127.0.0.1'):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex((host, port)) == 0


def lancer(nom, cmd):
    log = open(ROOT / f'{nom}.log', 'ab')
    p = subprocess.Popen(cmd, shell=True, cwd=ROOT, stdout=log,
                         stderr=subprocess.STDOUT, start_new_session=True)
    print(f'[boot] {nom} pid {p.pid}', flush=True)
    return p


def url_ngrok():
    try:
        d = json.load(urllib.request.urlopen('http://127.0.0.1:4040/api/tunnels', timeout=2))
        return next(t['public_url'] for t in d['tunnels'] if t['proto'] == 'https')
    except Exception:
        return None


# 0) CLI OpenCode — installer seulement si absent ou version différente
r = run('opencode', '--version')
v = r.stdout.strip().splitlines()[-1] if r.returncode == 0 else None
if not v or VERSION not in v:
    print(f'[boot] opencode {v or "absent"} → installation de @opencode/cli@{VERSION}', flush=True)
    run('npm', 'install', '-g', f'@opencode/cli@{VERSION}').check_returncode()
else:
    print(f'[boot] opencode déjà présent : {v}', flush=True)

try:
    auth = run('opencode', 'auth', 'list', timeout=15)
    msg = (auth.stdout or auth.stderr).strip()
    print('[boot] auth provider:', (msg[:160] or '(aucune sortie : prévoir `opencode auth login` une fois)'), flush=True)
except subprocess.TimeoutExpired:
    print('[boot] auth provider: timeout (non bloquant)', flush=True)

# 2) GitHub — re-login seulement si nécessaire
if run('gh', 'auth', 'status').returncode != 0:
    r = run('gh', 'auth', 'login', '--with-token', '--git-protocol', 'https', input=PAT + '\n')
    r.check_returncode()
    run('gh', 'auth', 'setup-git').check_returncode()
    print('[boot] gh authentifié', flush=True)
else:
    print('[boot] gh déjà authentifié', flush=True)

# 3) ngrok — config reconstruite à chaque runtime
NGROK_CFG = Path('/root/.config/ngrok/ngrok.yml')
NGROK_CFG.parent.mkdir(parents=True, exist_ok=True)
NGROK_CFG.write_text(
    "version: '3'\nagent:\n"
    f"  authtoken: {NTK}\n"
    "  tunnels:\n"
    "    opencode:\n"
    "      proto: http\n"
    "      addr: 'http://localhost:4096'\n"
)
print('[boot] ngrok.yml écrit', flush=True)

# 4) SERVE d'abord, TUNNEL ensuite — c'est l'ordre que tu avais décrit
if not port_open(4096):
    lancer('opencode', 'opencode serve --hostname 0.0.0.0 --port 4096')
time.sleep(2)
if not port_open(4040):
    lancer('ngrok', 'ngrok start opencode --log stdout')

url = None
for _ in range(30):
    url = url_ngrok()
    if url:
        break
    time.sleep(1)
assert url, 'Pas de tunnel ngrok : lire /content/ngrok.log'

URL_FILE = ROOT / 'opencode-url.txt'
URL_FILE.write_text(url + '\n')
print('\nURL_CLIENT=' + url + '\n', flush=True)
print('[boot] prêt. Sur le PC : opencode --server <URL_CLIENT>', flush=True)


# 5) garde-fou : relance les processus morts et garde le kernel occupé
def veille():
    while True:
        time.sleep(30)
        if not port_open(4096):
            lancer('opencode', 'opencode serve --hostname 0.0.0.0 --port 4096')
        if not port_open(4040):
            lancer('ngrok', 'ngrok start opencode --log stdout')
        u = url_ngrok()
        if u:
            URL_FILE.write_text(u + '\n')
        _ = sum(i * i for i in range(20000))
        print('.', end='', flush=True)
        try:
            output.eval_js("document.dispatchEvent(new Event('mousemove'))")
        except Exception:
            pass


threading.Thread(target=veille, daemon=True).start()
