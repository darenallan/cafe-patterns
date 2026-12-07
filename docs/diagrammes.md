## Partie B : diagramme de séquence « servir un client »

Le joueur donne la bonne boisson à Alice, qui est encore contente.
Le Comptoir délègue au Client, le Client délègue à son état (State), puis le Comptoir prévient ses observateurs (Observer).

```mermaid
sequenceDiagram
    actor Joueur
    participant Comptoir
    participant Alice as Alice : Client
    participant Etat as EtatContent
    participant Caisse
    participant Journal

    Joueur->>Comptoir: servir("latte")
    Comptoir->>Alice: recevoir("latte")
    Alice->>Etat: recevoir(Alice, "latte")
    Note over Etat: bonne boisson : pourboire = 2
    Etat->>Alice: changer_etat(EtatServi())
    Etat-->>Alice: True
    Alice-->>Comptoir: True
    Note over Comptoir: retire Alice de la file
    Comptoir->>Caisse: notifier("client_servi", Alice)
    Note over Caisse: points += 10 + 2
    Comptoir->>Journal: notifier("client_servi", Alice)
    Journal-->>Joueur: « Alice est servi ! (pourboire : 2) »
    Comptoir-->>Joueur: True
```
