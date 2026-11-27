"""Client Windows : secrets dans le coffre OS, une cellule Colab, un seul bouton."""
import os
import pathlib
import shutil
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import keyring

try:
    import demarrer_colab
except Exception:
    demarrer_colab = None

SERVICE = 'ClientOpenCode'
BASE = pathlib.Path(__file__).resolve().parent
CLES = {
    'pat': 'github_pat',
    'ngrok': 'ngrok_token',
    'mot_de_passe': 'opencode_password',
    'notebook': 'colab_notebook_url',
}


def lire(cle):
    return keyring.get_password(SERVICE, CLES[cle]) or ''


def ecrire(cle, valeur):
    if valeur:
        keyring.set_password(SERVICE, CLES[cle], valeur)
    else:
        try:
            keyring.delete_password(SERVICE, CLES[cle])
        except keyring.errors.PasswordDeleteError:
            pass


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Client OpenCode — Colab')
        self.geometry('620x430')
        self.resizable(False, False)

        self.notebook = tk.StringVar(value=lire('notebook'))
        self.url = tk.StringVar()
        self.pwd = tk.StringVar()
        self.pat = tk.StringVar(value=lire('pat'))
        self.ngrok = tk.StringVar(value=lire('ngrok'))
        self.memo_pwd = tk.BooleanVar(value=False)

        cadre = ttk.Frame(self, padding=12)
        cadre.pack(fill='both', expand=True)

        lignes = [
            ('Notebook Colab', self.notebook, False),
            ('URL ngrok (détectée)', self.url, False),
            ('Mot de passe OpenCode', self.pwd, True),
            ('PAT GitHub (favori)', self.pat, True),
            ('Token ngrok (favori)', self.ngrok, True),
        ]
        for i, (label, var, secret) in enumerate(lignes):
            ttk.Label(cadre, text=label).grid(row=i, column=0, sticky='w', pady=4)
            ttk.Entry(cadre, textvariable=var, show='*' if secret else '', width=68).grid(
                row=i, column=1, sticky='ew', pady=4, padx=(8, 0)
            )

        ttk.Checkbutton(
            cadre, text='Mémoriser aussi le mot de passe OpenCode',
            variable=self.memo_pwd
        ).grid(row=len(lignes), column=1, sticky='w', pady=6)

        boutons = ttk.Frame(cadre)
        boutons.grid(row=len(lignes) + 1, column=0, columnspan=2, pady=18)
        ttk.Button(boutons, text='Enregistrer les favoris', command=self.enregistrer).pack(side='left', padx=4)
        ttk.Button(boutons, text='Copier la cellule', command=self.copier_cellule).pack(side='left', padx=4)
        ttk.Button(boutons, text='Démarrer (Colab + client)', command=self.demarrer).pack(side='left', padx=4)
        ttk.Button(boutons, text='Connecter seulement', command=self.connecter).pack(side='left', padx=4)

        self.statut = tk.StringVar(value='Prêt.')
        ttk.Label(cadre, textvariable=self.statut, foreground='#555').grid(
            row=len(lignes) + 2, column=0, columnspan=2, sticky='w', pady=6
        )

    def valeurs(self):
        pat = self.pat.get() or lire('pat')
        ngrok = self.ngrok.get() or lire('ngrok')
        pwd = self.pwd.get() or lire('mot_de_passe')
        if not (pat and ngrok and pwd):
            raise ValueError('Il manque PAT GitHub, token ngrok ou mot de passe OpenCode.')
        return pat, ngrok, pwd

    def enregistrer(self):
        ecrire('pat', self.pat.get())
        ecrire('ngrok', self.ngrok.get())
        ecrire('notebook', self.notebook.get())
        if self.memo_pwd.get():
            ecrire('mot_de_passe', self.pwd.get())
        self.statut.set('Favoris enregistrés dans le coffre Windows.')

    def cellule(self):
        pat, ngrok, pwd = self.valeurs()
        source = (BASE / 'bootstrap_colab.py').read_text(encoding='utf-8')
        return (source.replace('__GH_PAT__', pat)
                      .replace('__NGROK_TOKEN__', ngrok)
                      .replace('__OPENCODE_PASSWORD__', pwd))

    def copier_cellule(self):
        try:
            self.clipboard_clear()
            self.clipboard_append(self.cellule())
            self.statut.set('Cellule copiée. Colle-la dans la cellule 1 de Colab.')
        except Exception as e:
            messagebox.showerror('Erreur', str(e))

    def connecter(self):
        url = self.url.get().strip()
        if not url:
            messagebox.showwarning('URL manquante', 'Lance d’abord Colab, ou colle l’URL ngrok.')
            return
        _, _, pwd = self.valeurs()
        exe = shutil.which('opencode')
        if not exe:
            messagebox.showerror('OpenCode absent', 'Installe le client OpenCode sur ce PC.')
            return
        env = os.environ.copy()
        env['OPENCODE_PASSWORD'] = pwd
        subprocess.Popen([exe, '--server', url], env=env)
        self.statut.set('Client lancé : ' + url)

    def demarrer(self):
        if demarrer_colab is None:
            messagebox.showerror('Playwright absent', 'Relance depuis le .exe construit par build.bat.')
            return
        notebook = self.notebook.get().strip() or lire('notebook')
        if not notebook:
            messagebox.showwarning('Notebook manquant', 'Renseigne l’URL du notebook Colab.')
            return

        def tache():
            try:
                self.statut.set('Ouverture du notebook Colab…')
                cellule = self.cellule()
                profil = str(pathlib.Path.home() / '.client-opencode-profil')
                url = demarrer_colab.demarrer(notebook, cellule, profil, headless=True)
                self.after(0, lambda: self.url.set(url))
                self.after(0, lambda: self.statut.set('Colab prêt : ' + url))
                self.after(0, self.connecter)
            except Exception as e:
                self.after(0, lambda: messagebox.showerror('Démarrage impossible', str(e)))
                self.after(0, lambda: self.statut.set('Échec — utilise « Copier la cellule ».'))

        threading.Thread(target=tache, daemon=True).start()


if __name__ == '__main__':
    App().mainloop()
