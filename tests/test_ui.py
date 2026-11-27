"""Test d'instanciation de l'interface Tkinter.

Sauté si aucun affichage n'est disponible. Sous Linux :
    xvfb-run -a python3 -m pytest tests/test_ui.py -q
"""
import os
import pathlib
import sys
import types

import pytest

BASE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))


@pytest.fixture
def faux_keyring():
    k = types.ModuleType('keyring')
    secrets = {
        'github_pat': 'ghp_FAKE',
        'ngrok_token': 'ngrok_FAKE',
        'colab_notebook_url': 'https://colab.research.google.com/drive/fake',
    }
    k.get_password = lambda service, key: secrets.get(key, '')
    k.set_password = lambda service, key, value: None
    k.delete_password = lambda service, key: None
    k.errors = types.SimpleNamespace(PasswordDeleteError=Exception)
    ancien = sys.modules.get('keyring')
    sys.modules['keyring'] = k
    yield k
    if ancien is None:
        sys.modules.pop('keyring', None)
    else:
        sys.modules['keyring'] = ancien


def test_interface_sinstancie(faux_keyring):
    if not os.environ.get('DISPLAY') and sys.platform != 'win32':
        pytest.skip('aucun affichage : utiliser xvfb-run')
    import client
    app = client.App()
    app.update_idletasks()
    assert app.winfo_reqwidth() > 600
    assert app.winfo_reqheight() > 500
    app._maj_etape()
    assert app.etape.get().endswith('/ 4')
    app._ecrire('OK', 'test sans secret réel')
    assert 'test sans secret réel' in app.log.get('1.0', 'end')
    app.destroy()
