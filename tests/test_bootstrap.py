"""Tests isolés : aucun secret réel, aucun réseau, aucun processus lancé."""
import importlib.util
import io
import json
import os
import pathlib
import subprocess
import sys
import threading
import time
import types
from contextlib import redirect_stdout
from unittest import mock

BASE = pathlib.Path(__file__).resolve().parents[1]
SOURCE = (BASE / 'bootstrap_colab.py').read_text(encoding='utf-8')
FAKE_PAT = 'ghp_FAKE000000000000000000000000000000'
FAKE_NTK = 'ngrok_FAKE00000000000000000000000000000'
FAKE_PWD = 'fake-password-never-print'
FAKE_URL = 'https://test-tunnel.ngrok-free.dev'


class FauxResultat:
    def __init__(self, code=0, out='', err=''):
        self.returncode = code
        self.stdout = out
        self.stderr = err

    def check_returncode(self):
        if self.returncode:
            raise subprocess.CalledProcessError(self.returncode, 'cmd')


class FauxProcessus:
    pid = 4242


class FauxSocket:
    def __init__(self, ports_ouverts):
        self.ports_ouverts = ports_ouverts
        self.port = None

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def settimeout(self, _):
        pass

    def connect_ex(self, addr):
        return 0 if addr[1] in self.ports_ouverts else 1


class FauxThread:
    instances = []

    def __init__(self, target=None, daemon=None):
        self.target = target
        self.daemon = daemon
        FauxThread.instances.append(self)

    def start(self):
        pass  # on ne veut pas lancer la boucle infinie


def faux_module_colab():
    google = types.ModuleType('google')
    colab = types.ModuleType('google.colab')
    secrets = {
        'GH_PAT': FAKE_PAT,
        'NGROK_AUTHTOKEN': FAKE_NTK,
        'OPENCODE_PASSWORD': FAKE_PWD,
    }
    colab.userdata = types.SimpleNamespace(get=lambda k: secrets[k])
    colab.output = types.SimpleNamespace(eval_js=lambda _js: None)
    google.colab = colab
    return google, colab


def executer_cellule(tmp_path, *, version_presente=True, gh_deja_auth=False,
                     ports_ouverts=()):
    source = SOURCE.replace("ROOT = Path('/content')", f'ROOT = Path({str(tmp_path)!r})')
    source = source.replace(
        "NGROK_CFG = Path('/root/.config/ngrok/ngrok.yml')",
        f'NGROK_CFG = Path({str(tmp_path / "ngrok.yml")!r})'
    )
    evenements = []
    sortie = io.StringIO()

    google, colab = faux_module_colab()

    def faux_run(args, **kw):
        evenements.append(('run', tuple(args)))
        if args[:2] == ('opencode', '--version'):
            return FauxResultat(0 if version_presente else 1,
                                'opencode v2.4.2' if version_presente else '')
        if args[:2] == ('npm', 'install'):
            return FauxResultat()
        if args[:2] == ('gh', 'auth') and args[2] == 'status':
            return FauxResultat(0 if gh_deja_auth else 1)
        return FauxResultat()

    def faux_popen(cmd, **kw):
        evenements.append(('popen', cmd))
        return FauxProcessus()

    class FauxReponse:
        def read(self):
            return json.dumps({'tunnels': [
                {'proto': 'https', 'public_url': FAKE_URL},
                {'proto': 'tcp', 'public_url': 'tcp://autre'},
            ]}).encode()

    ancien = {k: os.environ.get(k) for k in ('GH_CONFIG_DIR', 'OPENCODE_PASSWORD')}
    try:
        with mock.patch.dict(sys.modules, {'google': google, 'google.colab': colab}), \
             mock.patch.object(subprocess, 'run', faux_run), \
             mock.patch.object(subprocess, 'Popen', faux_popen), \
             mock.patch.object(threading, 'Thread', FauxThread), \
             mock.patch.object(time, 'sleep', lambda _s: None), \
             mock.patch('urllib.request.urlopen', lambda *_a, **_kw: FauxReponse()), \
             mock.patch('socket.socket', lambda *_a, **_kw: FauxSocket(ports_ouverts)), \
             redirect_stdout(sortie):
            exec(compile(source, 'bootstrap_colab.py', 'exec'), {'__name__': '__main__'})
    finally:
        for k, v in ancien.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return evenements, sortie.getvalue(), tmp_path


def test_installation_passee_quand_opencode_absent(tmp_path):
    evenements, _, _ = executer_cellule(tmp_path, version_presente=False)
    commandes = [e[1] for e in evenements if e[0] == 'run']
    assert ('npm', 'install', '-g', '@opencode/cli@2.4.2') in commandes


def test_pas_reinstallation_si_version_correcte(tmp_path):
    evenements, _, _ = executer_cellule(tmp_path, version_presente=True)
    commandes = [e[1] for e in evenements if e[0] == 'run']
    assert not any(c[:2] == ('npm', 'install') for c in commandes)


def test_ordre_serveur_avant_tunnel(tmp_path):
    evenements, _, _ = executer_cellule(tmp_path)
    pops = [e[1] for e in evenements if e[0] == 'popen']
    assert len(pops) == 2
    assert 'opencode serve' in pops[0]
    assert 'ngrok start opencode' in pops[1]


def test_gh_login_uniquement_si_necessaire(tmp_path):
    evenements, _, _ = executer_cellule(tmp_path, gh_deja_auth=False)
    commandes = [e[1] for e in evenements if e[0] == 'run']
    assert ('gh', 'auth', 'status') in commandes
    assert any(c[:3] == ('gh', 'auth', 'login') for c in commandes)

    evenements, _, _ = executer_cellule(tmp_path, gh_deja_auth=True)
    commandes = [e[1] for e in evenements if e[0] == 'run']
    assert not any(c[:3] == ('gh', 'auth', 'login') for c in commandes)


def test_url_et_config_ecrites(tmp_path):
    _, _, dossier = executer_cellule(tmp_path)
    assert (dossier / 'opencode-url.txt').read_text().strip() == FAKE_URL
    cfg = (dossier / 'ngrok.yml').read_text()
    assert FAKE_NTK in cfg
    assert 'addr: \'http://localhost:4096\'' in cfg


def test_mot_de_passe_jamais_affiche(tmp_path):
    _, sortie, _ = executer_cellule(tmp_path)
    assert FAKE_PWD not in sortie
    assert FAKE_PAT not in sortie
    assert FAKE_NTK not in sortie


def test_veille_demarree_en_daemon(tmp_path):
    FauxThread.instances.clear()
    executer_cellule(tmp_path)
    assert len(FauxThread.instances) == 1
    assert FauxThread.instances[0].daemon is True
    assert callable(FauxThread.instances[0].target)


def test_watchdog_relance_serveur_puis_tunnel(tmp_path, monkeypatch):
    FauxThread.instances.clear()
    executer_cellule(tmp_path)
    cible = FauxThread.instances[0].target
    compteur = {'n': 0}

    def sleep_puis_arret(_s):
        compteur['n'] += 1
        if compteur['n'] > 1:
            raise Arret()

    monkeypatch.setattr(time, 'sleep', sleep_puis_arret)
    monkeypatch.setattr('urllib.request.urlopen', lambda *_a, **_kw: None)

    # Cas 1 : ports ouverts, aucun relancement
    ouverts = []
    monkeypatch.setattr('socket.socket', lambda *_a, **_kw: FauxSocket((4096, 4040)))
    monkeypatch.setattr(subprocess, 'Popen',
                        lambda cmd, **kw: (ouverts.append(cmd), FauxProcessus())[1])
    try:
        cible()
    except Arret:
        pass
    assert ouverts == []

    # Cas 2 : ports fermés, relance dans le bon ordre
    compteur['n'] = 0
    fermes = []
    monkeypatch.setattr('socket.socket', lambda *_a, **_kw: FauxSocket(()))
    monkeypatch.setattr(subprocess, 'Popen',
                        lambda cmd, **kw: (fermes.append(cmd), FauxProcessus())[1])
    try:
        cible()
    except Arret:
        pass
    assert len(fermes) == 2
    assert 'opencode serve' in fermes[0]
    assert 'ngrok start opencode' in fermes[1]


class Arret(Exception):
    pass


def test_injection_des_secrets_dans_la_cellule():
    texte = SOURCE
    assert texte.count('__GH_PAT__') == 1
    assert texte.count('__NGROK_TOKEN__') == 1
    assert texte.count('__OPENCODE_PASSWORD__') == 1
    injecte = (texte.replace('__GH_PAT__', FAKE_PAT)
                    .replace('__NGROK_TOKEN__', FAKE_NTK)
                    .replace('__OPENCODE_PASSWORD__', FAKE_PWD))
    assert '__GH_PAT__' not in injecte
    assert FAKE_PWD in injecte


def charger_module_demarrer():
    sys.modules['playwright'] = types.ModuleType('playwright')
    sync = types.ModuleType('playwright.sync_api')
    sync.sync_playwright = lambda: None
    sync.TimeoutError = Exception
    sys.modules['playwright.sync_api'] = sync
    spec = importlib.util.spec_from_file_location('demarrer_colab', BASE / 'demarrer_colab.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_regex_url_du_module_playwright():
    module = charger_module_demarrer()
    assert module.URL_RE.search('sortie ' + FAKE_URL + ' fin').group(0) == FAKE_URL
    assert module.URL_RE.search('aucune url ici') is None


def test_pilotage_navigateur_tape_cellule_et_lit_url(monkeypatch):
    module = charger_module_demarrer()
    actions = []

    class FauxClavier:
        def press(self, touche):
            actions.append(('press', touche))

        def insert_text(self, texte):
            actions.append(('type', texte))

    class FauxPage:
        keyboard = FauxClavier()
        corps = ' Journal\nURL_CLIENT=' + FAKE_URL + '\n'

        def goto(self, url, **kw):
            actions.append(('goto', url))

        def locator(self, selecteur):
            actions.append(('locator', selecteur))
            return self

        @property
        def first(self):
            return self

        def wait(self, **kw):
            actions.append(('wait', kw))

        def click(self):
            actions.append(('click',))

        def inner_text(self, **kw):
            return self.corps

        def wait_for_timeout(self, ms):
            actions.append(('pause', ms))

    class FauxContexte:
        def __init__(self):
            self.pages = [FauxPage()]
            self.ferme = False

        def close(self):
            self.ferme = True

    ctx = FauxContexte()

    class FauxChromium:
        def launch_persistent_context(self, profil, **kw):
            actions.append(('profil', profil, kw.get('headless')))
            return ctx

    class FauxPlaywright:
        chromium = FauxChromium()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(module, 'sync_playwright', lambda: FauxPlaywright())
    resultat = module.demarrer('https://colab.example/notebook', 'CELLULE DE TEST', '/tmp/profil')

    assert resultat == FAKE_URL
    assert ('goto', 'https://colab.example/notebook') in actions
    assert ('type', 'CELLULE DE TEST') in actions
    assert ('press', 'Shift+Enter') in actions
    assert ('profil', '/tmp/profil', True) in actions
    assert ctx.ferme is True
