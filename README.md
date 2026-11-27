# Client OpenCode — Colab (Windows)

But : ne saisir que le **mot de passe OpenCode** à chaque session. Le **PAT GitHub**
et le **token ngrok** restent dans le coffre Windows (Windows Credential Manager,
via `keyring`). Un seul bouton prépare Colab puis lance le client local.

## Séquence exacte

1. Secrets lus (client Windows) ou Secrets Colab.
2. **Installation de `@opencode/cli@2.4.2`** si l’CLI est absente du runtime.
3. `opencode auth list` (avertissement non bloquant si vide : prévoir un
   `opencode auth login` la première fois).
4. `gh auth login --with-token` avec le PAT, seulement si nécessaire.
5. `/root/.config/ngrok/ngrok.yml` réécrit avec le token.
6. `opencode serve --hostname 0.0.0.0 --port 4096`.
7. `ngrok start opencode` → tunnel vers `localhost:4096`.
8. URL lue sur `http://127.0.0.1:4040/api/tunnels`.
9. Sur le PC : `opencode --server <URL>` avec `OPENCODE_PASSWORD`.

L’ordre **serve avant tunnel** est essentiel : ngrok expose un service déjà vivant.

## Construction

Sur un PC Windows avec Python :

```bat
build.bat
```

Puis copier `dist\ClientOpenCode.exe` et le lancer.

## Premier lancement

1. « Enregistrer les favoris » : PAT GitHub, token ngrok, URL du notebook Colab.
2. Ouvrir une fois la fenêtre de navigateur visible si Google demande le login :
   modifier `headless=True` en `headless=False` dans `client.py` le temps de
   connecter le profil, puis remettre `True`.
3. « Démarrer (Colab + client) » : le notebook s’ouvre en arrière-plan, la
   cellule s’exécute, l’URL est détectée, le client se lance.

## Repli manuel

Colab n’a pas d’API publique pour exécuter une cellule. Si l’automatisation
casse (DOM modifié, challenge Google), « Copier la cellule » dépose dans le
presse-papier la cellule complète avec les secrets injectés : tu la colles dans
Colab, puis « Connecter seulement ».

## Sécurité

- Aucun token n’est écrit en clair dans un fichier du dossier : ils sont dans
  Windows Credential Manager via `keyring`.
- Le mot de passe n’est pas affiché par la cellule Colab.
- La cellule générée contient temporairement les secrets dans le presse-papier :
  vide-le après usage si tu es sur un poste partagé.
- Le profil navigateur `~/.client-opencode-profil` contient une session Google :
  considère-le comme sensible.

## Vérifications effectuées

11 tests isolés dans `tests/test_bootstrap.py` : aucun secret réel, aucun réseau,
aucun processus lancé. Ils couvrent l’installation conditionnelle de
`@opencode/cli@2.4.2`, l’ordre serveur avant tunnel, le login GitHub conditionnel,
l’écriture du fichier d’URL, la non-diffusion des secrets dans la sortie, le
redémarrage du garde-fou dans l’ordre serveur puis tunnel, l’injection des
placeholders et le pilotage navigateur (saisie de la cellule + lecture de l’URL).

Commande : `python3 -m pytest tests/test_bootstrap.py -q` → 11 passed.

L’interface `client.py` est en outre instanciée sous Xvfb pendant la revue :
`xvfb-run -a python3 -c "…; client.App().update_idletasks()…"`. Ce test a
détecté et fait corriger une spécification `pady` invalide en Tkinter.

## Design

L’interface suit une charte d’instrument de travail sombre (Linear / Raycast /
Warp) : une seule couleur d’accent, dense, état visible en permanence, raccourcis
clavier. Voir [docs/README.md](docs/README.md) et les quatre visuels du dossier
`docs/`.

## Améliorations évaluées en ligne

- `opencode pair --remote --yes` existe bien et est non interactif, **mais** le
  lien de pairing est réservé au navigateur et à l’app. Le client CLI exige
  l’URL de base + `OPENCODE_PASSWORD` (issue anomalyco/opencode#59651). Donc le
  flux actuel URL ngrok + mot de passe reste le bon pour ton client.

- Une CLI Google officielle pour Colab existe (`googlecolab/google-colab-cli`,
  `colab new/exec/ssh`), avec liveness gérée par le backend depuis le
  2026-09-25. **Mais** elle ne supporte pas Windows et utilise des tokens de
  session non accessibles depuis l’extérieur (`userdata.get` échoue en mode CLI).
  Elle reste une option via WSL/Linux, pas un remplacement direct de l’outil Windows.

- Les secrets Colab sont bien persistants par compte Google, mais seulement
  lisibles depuis l’interface Colab : un pilotage externe doit injecter les
  valeurs via la cellule générée — c’est précisément ce que fait le bouton
  « Copier la cellule ».
