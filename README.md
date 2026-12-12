# Caffé Octa

Binôme : TIENDREBEOGO Daren Allan et LOUMOUNGUI Colombe

Tu es le barista. Prépare la bonne boisson avant que le client perde patience. Partie en 10 clients.

## Lancer le jeu

```bash
pip install -r requirements.txt
python main.py        # version terminal
python interface.py   # version graphique (pygame)
```

Dans la version graphique, les clients entrent dans le café, font la queue et montrent leur commande dans une bulle. Clique sur une base puis sur les suppléments, puis sur « Servir » (« Vider » pour recommencer la préparation). Chaque client a 10 à 15 secondes de patience, et une mauvaise boisson lui en coûte 2.

À chaque tour, un client arrive et commande une boisson. Tape ta préparation, par exemple `café miel chantilly` (les accents et l'ordre des suppléments ne comptent pas). Le client devient impatient puis s'en va si tu tardes ou si tu te trompes. Tape `q` pour quitter.

## Lancer les tests

```bash
python -m pytest
```

## Les patterns

| Pattern | Famille | Fichier |
|---|---|---|
| Builder | Création | `cafe/fabriques.py` |
| Fabrique simple | Création | `cafe/fabriques.py` |
| Decorator | Structure | `cafe/boissons.py` |
| State | Comportement | `cafe/clients.py` |
| Observer | Comportement | `cafe/comptoir.py` |
| Strategy | Comportement | `cafe/services.py` |

Les diagrammes (classes et séquence) sont dans `docs/diagrammes.md` (code Mermaid) et en images dans le dossier `DIAGRAMME/`. Le rapport est dans `docs/rapport.docx`.

## Installer sur un nouveau PC (Windows)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python interface.py
```
