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

    Joueur->>Comptoir: servir(boisson)
    Comptoir->>Alice: recevoir(boisson)
    Alice->>Etat: recevoir(Alice, boisson)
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

## Diagramme de classes (tout le projet)

```mermaid
classDiagram
    direction LR

    %% --- Decorator (boissons.py) ---
    class Boisson {
        <<abstract>>
        +nom_base
        +supplements
        +ingredients() list
        +correspond_a(attendue) bool
    }
    class BoissonSimple
    class Supplement {
        -_boisson : Boisson
    }
    Boisson <|-- BoissonSimple
    Boisson <|-- Supplement
    Supplement o-- Boisson : enveloppe
    BoissonSimple <|-- Cafe
    BoissonSimple <|-- The
    BoissonSimple <|-- Lait
    Supplement <|-- Miel
    Supplement <|-- Epices
    Supplement <|-- Chantilly

    %% --- Builder + fabrique simple (fabriques.py) ---
    class BoissonBuilder {
        +base(nom) BoissonBuilder
        +ajouter(nom) BoissonBuilder
        +construire() Boisson
        +depuis_texte(texte)$ Boisson
    }
    class FabriqueClients {
        +creer_commande() Boisson
        +creer() Client
    }
    BoissonBuilder ..> Boisson : crée
    FabriqueClients ..> BoissonBuilder : utilise
    FabriqueClients ..> Client : crée

    %% --- State (clients.py) ---
    class Client {
        +nom
        +commande : Boisson
        +patience
        +pourboire
        +attendre()
        +recevoir(boisson) bool
        +changer_etat(etat)
    }
    class EtatClient {
        <<abstract>>
        +attendre(client)
        +recevoir(client, boisson) bool
    }
    Client --> EtatClient : etat
    EtatClient <|-- EtatContent
    EtatClient <|-- EtatImpatient
    EtatClient <|-- EtatServi
    EtatClient <|-- EtatParti

    %% --- Observer (comptoir.py) ---
    class Comptoir {
        +abonner(obs)
        +desabonner(obs)
        +accueillir(client)
        +servir(boisson) bool
        +faire_patienter()
    }
    class ObservateurComptoir {
        <<abstract>>
        +notifier(evenement, client)
    }
    Comptoir "1" o-- "*" ObservateurComptoir
    Comptoir "1" o-- "*" Client : file
    ObservateurComptoir <|-- Caisse
    ObservateurComptoir <|-- Journal

    %% --- Strategy (services.py) ---
    class StrategieScore {
        <<abstract>>
        +calculer(client) int
    }
    StrategieScore <|-- ScoreFixe
    StrategieScore <|-- ScoreAvecBonus
    Caisse --> StrategieScore : strategie
```
