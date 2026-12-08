# Café Patterns

Binôme : TIENDREBEOGO Daren Allan et LOUMOUNGUI Colombe

Tu es le barista. Prépare la bonne boisson avant que le client perde patience. Partie en 10 clients.

## Lancer le jeu

```bash
pip install -r requirements.txt
python main.py
```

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

Les diagrammes (classes et séquence) sont dans `docs/diagrammes.md`, la justification des patterns dans `docs/rapport.md`.
