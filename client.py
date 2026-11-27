"""Client Windows : secrets dans le coffre OS, une cellule Colab, un seul bouton.

Design : instrument de travail sombre, densité compacte, une seule couleur
d'accent, état toujours visible. Références : Linear, Raycast, Warp.
"""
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

# Palette — un seul accent (indigo), surfaces en graphite, pas d'ombre.
BG = '#0b0c0e'
PANEL = '#121417'
PANEL_2 = '#171a1e'
LINE = '#2a2e35'
TEXT = '#f7f8f8'
MUTED = '#9ca3af'
ACCENT = '#5e6ad2'
ACCENT_HOVER = '#6e78dc'
GREEN = '#3ecf8e'
AMBER = '#fbbf24'
RED = '#f87171'
MONO = 'Consolas'
SANS = 'Segoe UI'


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
        self.geometry('860x690')
        self.minsize(860, 690)
        self.configure(bg=BG)
        self._styles()

        self.notebook = tk.StringVar(value=lire('notebook'))
        self.url = tk.StringVar()
        self.pwd = tk.StringVar()
        self.pat = tk.StringVar(value=lire('pat'))
        self.ngrok = tk.StringVar(value=lire('ngrok'))
        self.memo_pwd = tk.BooleanVar(value=False)
        self.statut = tk.StringVar(value='PRÊT')
        self.detail = tk.StringVar(value='En attente d’une action.')
        self.etape = tk.StringVar(value='0 / 4')
        self.velocity = tk.StringVar(value='')

        racine = ttk.Frame(self, style='Fond.TFrame', padding=(20, 16, 20, 12))
        racine.pack(fill='both', expand=True)
        racine.columnconfigure(0, weight=1)
        racine.rowconfigure(4, weight=1)

        self._entete(racine)
        self._carte_connexion(racine)
        self._carte_secrets(racine)
        self._barre_actions(racine)
        self._journal(racine)
        self._pied(racine)

        self.protocol('WM_DELETE_WINDOW', self.destroy)

    def _styles(self):
        s = ttk.Style()
        s.theme_use('clam')
        s.configure('Fond.TFrame', background=BG)
        s.configure('Carte.TFrame', background=PANEL, borderwidth=1,
                    relief='solid')
        s.configure('Titre.TLabel', background=PANEL, foreground=TEXT,
                    font=(SANS, 14, 'bold'))
        s.configure('SousTitre.TLabel', background=PANEL, foreground=MUTED,
                    font=(SANS, 9))
        s.configure('Champ.TLabel', background=PANEL, foreground=MUTED,
                    font=(SANS, 9))
        s.configure('Code.TLabel', background=PANEL_2, foreground=GREEN,
                    font=(MONO, 10), padding=(10, 6))
        s.configure('Info.TLabel', background=BG, foreground=MUTED,
                    font=(MONO, 9))
        s.configure('TEntry', fieldbackground=PANEL_2, foreground=TEXT,
                    insertcolor=TEXT, borderwidth=1, relief='solid',
                    padding=8, font=(MONO, 10))
        s.map('TEntry', bordercolor=[('focus', ACCENT), ('!focus', LINE)],
              lightcolor=[('focus', ACCENT), ('!focus', LINE)],
              darkcolor=[('focus', ACCENT), ('!focus', LINE)])
        s.configure('TCheckbutton', background=PANEL, foreground=MUTED,
                    font=(SANS, 9))
        s.configure('Principal.TButton', background=ACCENT, foreground='#ffffff',
                    borderwidth=0, padding=(16, 10), font=(SANS, 10, 'bold'))
        s.map('Principal.TButton', background=[('active', ACCENT_HOVER)])
        s.configure('Secondaire.TButton', background=PANEL_2, foreground=TEXT,
                    borderwidth=1, padding=(12, 9), font=(SANS, 9))
        s.map('Secondaire.TButton', background=[('active', '#20242a')],
              bordercolor=[('active', ACCENT)])
        s.configure('TVertical.TScrollbar', background=PANEL_2,
                    troughcolor=BG, borderwidth=0, arrowcolor=MUTED)

    def _entete(self, parent):
        h = ttk.Frame(parent, style='Carte.TFrame', padding=(18, 14))
        h.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        ttk.Label(h, text='◆  CLIENT OPENCODE', style='Titre.TLabel').pack(side='left')
        ttk.Label(h, text='/  COLAB', style='SousTitre.TLabel').pack(side='left', padx=(8, 0), pady=(4, 0))
        ttk.Label(h, text='v2.4.2', style='SousTitre.TLabel').pack(side='right', pady=(4, 0))
        self.voyant = tk.Canvas(h, width=10, height=10, bg=PANEL,
                                highlightthickness=0)
        self.voyant.pack(side='right', padx=(0, 10))
        self.voyant.create_oval(1, 1, 9, 9, fill=MUTED, outline='')

    def _carte_connexion(self, parent):
        c = ttk.Frame(parent, style='Carte.TFrame', padding=(18, 14))
        c.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        c.columnconfigure(1, weight=1)
        ttk.Label(c, text='CONNEXION', style='Champ.TLabel').grid(row=0, column=0, sticky='w')
        ttk.Label(c, textvariable=self.etape, style='Code.TLabel').grid(row=0, column=1, sticky='e')
        champs = [
            ('Notebook Colab', self.notebook, False,
             'https://colab.research.google.com/drive/…'),
            ('URL publique ngrok', self.url, False,
             'détectée automatiquement après le démarrage'),
            ('Mot de passe OpenCode', self.pwd, True,
             'saisi à chaque session, jamais écrit sur le disque'),
        ]
        for i, (label, var, secret, aide) in enumerate(champs, start=1):
            ttk.Label(c, text=label, style='Champ.TLabel').grid(row=i, column=0, sticky='w', pady=(8, 0))
            e = ttk.Entry(c, textvariable=var, show='•' if secret else '')
            e.grid(row=i, column=1, sticky='ew', pady=(6, 0), padx=(12, 0))
            if secret:
                e.bind('<KeyRelease>', self._maj_etape)

    def _carte_secrets(self, parent):
        c = ttk.Frame(parent, style='Carte.TFrame', padding=(18, 14))
        c.grid(row=2, column=0, sticky='ew', pady=(0, 10))
        c.columnconfigure(1, weight=1)
        ttk.Label(c, text='COFFRE WINDOWS', style='Champ.TLabel').grid(row=0, column=0, sticky='w')
        ttk.Label(c, text='mémorisés en permanence', style='SousTitre.TLabel').grid(row=0, column=1, sticky='e')
        for i, (label, var) in enumerate([
            ('PAT GitHub', self.pat), ('Token ngrok', self.ngrok)
        ], start=1):
            ttk.Label(c, text=label, style='Champ.TLabel').grid(row=i, column=0, sticky='w', pady=(8, 0))
            ttk.Entry(c, textvariable=var, show='•').grid(
                row=i, column=1, sticky='ew', pady=(6, 0), padx=(12, 0))
        ttk.Checkbutton(c, text='Mémoriser aussi le mot de passe OpenCode',
                        variable=self.memo_pwd,
                        command=self._maj_etape).grid(
                            row=3, column=1, sticky='w', pady=(10, 0))

    def _barre_actions(self, parent):
        b = ttk.Frame(parent, style='Fond.TFrame')
        b.grid(row=3, column=0, sticky='ew', pady=(2, 10))
        ttk.Button(b, text='Enregistrer les favoris',
                   style='Secondaire.TButton',
                   command=self.enregistrer).pack(side='left')
        ttk.Button(b, text='Copier la cellule',
                   style='Secondaire.TButton',
                   command=self.copier_cellule).pack(side='left', padx=(8, 0))
        self.bouton = ttk.Button(b, text='▶  Démarrer Colab + client',
                                 style='Principal.TButton',
                                 command=self.demarrer)
        self.bouton.pack(side='right')
        ttk.Button(b, text='Connecter seulement',
                   style='Secondaire.TButton',
                   command=self.connecter).pack(side='right', padx=(0, 8))

    def _journal(self, parent):
        c = ttk.Frame(parent, style='Carte.TFrame', padding=(0, 0))
        c.grid(row=4, column=0, sticky='nsew', pady=(0, 8))
        c.columnconfigure(0, weight=1)
        c.rowconfigure(1, weight=1)
        barre = ttk.Frame(c, style='Carte.TFrame', padding=(14, 8, 14, 4))
        barre.grid(row=0, column=0, sticky='ew')
        ttk.Label(barre, text='JOURNAL', style='Champ.TLabel').pack(side='left')
        ttk.Label(barre, textvariable=self.velocity, style='SousTitre.TLabel').pack(side='right')
        cadre = tk.Frame(c, bg=BG, bd=0)
        cadre.grid(row=1, column=0, sticky='nsew', padx=(1, 1), pady=(1, 1))
        self.log = tk.Text(cadre, bg=BG, fg=MUTED, bd=0, highlightthickness=0,
                           font=(MONO, 9), wrap='word', state='disabled',
                           padx=14, pady=8)
        self.log.pack(side='left', fill='both', expand=True)
        sb = ttk.Scrollbar(cadre, orient='vertical', command=self.log.yview)
        sb.pack(side='right', fill='y')
        self.log.configure(yscrollcommand=sb.set)
        self.log.tag_config('ok', foreground=GREEN)
        self.log.tag_config('info', foreground=AMBER)
        self.log.tag_config('err', foreground=RED)
        self.log.tag_config('dim', foreground='#6b7280')
        self._ecrire('INFO', 'Interface prête. PAT et token ngrok lus depuis le coffre Windows.')

    def _pied(self, parent):
        p = ttk.Frame(parent, style='Fond.TFrame')
        p.grid(row=5, column=0, sticky='ew')
        ttk.Label(p, textvariable=self.statut, style='Code.TLabel').pack(side='left')
        ttk.Label(p, textvariable=self.detail, style='Info.TLabel').pack(side='left', padx=(10, 0))
        ttk.Label(p, text='Ctrl+Entrée : démarrer   ·   Échap : quitter',
                  style='Info.TLabel').pack(side='right')
        self.bind('<Control-Return>', lambda _e: self.demarrer())
        self.bind('<Escape>', lambda _e: self.destroy())

    def _ecrire(self, niveau, message):
        tag = {'OK': 'ok', 'INFO': 'info', 'ERREUR': 'err'}.get(niveau, 'dim')
        self.log.configure(state='normal')
        self.log.insert('end', f'[{niveau:<5}] ', tag)
        self.log.insert('end', message + '\n', 'dim' if tag == 'dim' else tag)
        self.log.configure(state='disabled')
        self.log.see('end')
        self.statut.set(niveau)
        self.detail.set(message)

    def _voyant(self, couleur):
        self.voyant.delete('all')
        self.voyant.create_oval(1, 1, 9, 9, fill=couleur, outline='')

    def _maj_etape(self, *_):
        n = sum(bool(v.get()) for v in (self.notebook, self.pat, self.ngrok, self.pwd))
        self.etape.set(f'{min(n, 4)} / 4')
        self.velocity.set('prêt' if n == 4 else f'{4 - min(n, 4)} manquant(s)')
        self._voyant(GREEN if n == 4 else AMBER)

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
        self._ecrire('OK', 'Favoris enregistrés dans le coffre Windows.')
        self._maj_etape()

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
            self._ecrire('OK', 'Cellule copiée. Colle-la dans la cellule 1 de Colab.')
        except Exception as e:
            self._ecrire('ERREUR', str(e))
            messagebox.showerror('Erreur', str(e))

    def connecter(self):
        url = self.url.get().strip()
        if not url:
            messagebox.showwarning('URL manquante', 'Lance d’abord Colab, ou colle l’URL ngrok.')
            return
        try:
            _, _, pwd = self.valeurs()
        except ValueError as e:
            messagebox.showerror('Secret manquant', str(e))
            return
        exe = shutil.which('opencode')
        if not exe:
            messagebox.showerror('OpenCode absent', 'Installe le client OpenCode sur ce PC.')
            return
        env = os.environ.copy()
        env['OPENCODE_PASSWORD'] = pwd
        subprocess.Popen([exe, '--server', url], env=env)
        self._ecrire('OK', 'Client connecté à ' + url)
        self._voyant(GREEN)

    def demarrer(self):
        if demarrer_colab is None:
            self._ecrire('ERREUR', 'Playwright absent : relance depuis le .exe construit par build.bat.')
            messagebox.showerror('Playwright absent', 'Relance depuis le .exe construit par build.bat.')
            return
        notebook = self.notebook.get().strip() or lire('notebook')
        if not notebook:
            self._ecrire('ERREUR', 'URL du notebook Colab manquante.')
            messagebox.showwarning('Notebook manquant', 'Renseigne l’URL du notebook Colab.')
            return

        self.bouton.configure(state='disabled', text='…  Démarrage en cours')
        self.velocity.set('en cours')

        def tache():
            try:
                self.after(0, lambda: self._ecrire('INFO', 'Ouverture du notebook Colab…'))
                cellule = self.cellule()
                self.after(0, lambda: self._ecrire('OK', 'Secrets injectés dans la cellule (jamais affichés).'))
                profil = str(pathlib.Path.home() / '.client-opencode-profil')
                url = demarrer_colab.demarrer(notebook, cellule, profil, headless=True)
                self.after(0, lambda: self.url.set(url))
                self.after(0, lambda: self._ecrire('OK', 'Tunnel actif : ' + url))
                self.after(0, self.connecter)
            except Exception as e:
                self.after(0, lambda: self._ecrire('ERREUR', str(e)))
                self.after(0, lambda: messagebox.showerror('Démarrage impossible', str(e)))
            finally:
                self.after(0, lambda: self.bouton.configure(
                    state='normal', text='▶  Démarrer Colab + client'))
                self.after(0, self._maj_etape)

        threading.Thread(target=tache, daemon=True).start()


if __name__ == '__main__':
    App().mainloop()
