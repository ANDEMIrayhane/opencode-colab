"""Démarre le notebook Colab dans un navigateur persistant et récupère l'URL ngrok.

Attention : Colab n'a pas d'API publique d'exécution de cellule. Ce module pilote
donc un navigateur avec un profil Google persistant. C'est intrinsèquement fragile :
un changement de DOM Colab ou un challenge Google peut nécessiter une correction.
Un mode manuel reste disponible dans l'interface (bouton « Copier la cellule »).
"""
import re
import time

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

URL_RE = re.compile(r'https://[A-Za-z0-9.-]+\.ngrok-free\.dev')


def demarrer(notebook_url: str, cellule: str, profil: str,
             headless: bool = True, timeout: int = 240) -> str:
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            profil,
            headless=headless,
            args=['--no-sandbox', '--disable-dev-shm-usage'],
        )
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(notebook_url, wait_until='domcontentloaded', timeout=60000)

            cellule_dom = page.locator('.cell-input, .cm-editor, .CodeMirror').first
            cellule_dom.wait(timeout=60000)
            cellule_dom.click()
            page.keyboard.press('ControlOrMeta+A')
            page.keyboard.insert_text(cellule)
            page.keyboard.press('Shift+Enter')

            deadline = time.time() + timeout
            while time.time() < deadline:
                try:
                    texte = page.locator('body').inner_text(timeout=3000)
                except Exception:
                    texte = ''
                trouvé = URL_RE.search(texte)
                if trouvé:
                    return trouvé.group(0)
                page.wait_for_timeout(2000)
            raise RuntimeError('URL ngrok introuvable : exécution manuelle requise')
        except PWTimeout as e:
            raise RuntimeError('Colab n\'a pas répondu à temps : ' + str(e))
        finally:
            ctx.close()
