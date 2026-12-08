## Partie B : les clients et le comptoir

### State : l'humeur du client (`cafe/clients.py`)

**Le problème.** Un client ne réagit pas de la même façon selon le moment. Content, il laisse un pourboire. Impatient, il paie sans pourboire. Parti, on ne peut plus le servir. Servi, l'attente ne le concerne plus. Avec des `if self.humeur == ...` dans chaque méthode de `Client`, chaque nouvelle humeur aurait obligé à modifier toutes ces méthodes.

**Pourquoi State.** Chaque humeur devient une classe (`EtatContent`, `EtatImpatient`, `EtatServi`, `EtatParti`) qui sait quoi faire quand le client attend ou reçoit une boisson, et vers quel état passer ensuite. Le `Client` garde son état actuel et lui délègue `attendre()` et `recevoir()`. Ajouter une humeur, par exemple « ravi » avec un gros pourboire, revient à écrire une nouvelle classe : c'est le principe ouvert/fermé.

**Ce qu'il a coûté.** Il y a plus de classes pour un comportement qui tiendrait en quelques `if`. Les règles de passage d'un état à l'autre sont aussi réparties dans plusieurs classes, donc il faut le schéma pour voir le cycle complet. Pour éviter de dupliquer le code entre Content et Impatient, nous avons ajouté une classe de base commune, `_EtatEnAttente`.

### Observer : le comptoir prévient le reste du jeu (`cafe/comptoir.py`)

**Le problème.** Quand un client est servi, reçoit une mauvaise boisson ou part, plusieurs parties du jeu doivent réagir : le score, les messages à l'écran, et plus tard peut-être des sons ou des succès. Si le `Comptoir` appelait directement chacune d'elles, il dépendrait de tout le jeu et deviendrait une classe dieu.

**Pourquoi Observer.** Le `Comptoir` garde une liste d'objets `ObservateurComptoir` et leur envoie `notifier(evenement, client)`. La `Caisse` compte les points et le `Journal` écrit les messages, sans que le comptoir les connaisse. Une nouvelle réaction s'ajoute avec `abonner()`, sans modifier le comptoir. Le `Journal` reçoit sa fonction d'écriture par injection (`print` par défaut), ce qui permet de le tester sans affichage.

**Ce qu'il a coûté.** Le déroulement est moins visible : en lisant `servir()`, on ne voit pas directement qui réagit. Les événements sont des chaînes de caractères, donc une faute de frappe ne serait pas détectée par Python. Nous les avons regroupées dans des constantes (`CLIENT_SERVI`, etc.) pour limiter ce risque.

## Les patterns de création : Builder et fabrique simple (`cafe/fabriques.py`)

### Builder : préparer une boisson

**Le problème.** Une boisson est une pile de décorateurs : `Chantilly(Miel(Cafe()))`. Écrire cette imbrication partout (dans le jeu, pour les commandes des clients, dans les tests) est illisible, et rien ne vérifie la recette (pas de base, ingrédient inconnu, trop de suppléments).

**Pourquoi Builder.** `BoissonBuilder().base("café").ajouter("miel").construire()` assemble la boisson étape par étape. Chaque méthode renvoie `self` pour enchaîner les appels, et toute la validation est regroupée dans `construire()`. `depuis_texte()` transforme directement la saisie du joueur (« café miel ») en boisson. Le reste du jeu n'a pas à savoir qu'une boisson est faite de décorateurs.

**Ce qu'il a coûté.** C'est une classe de plus, et chaque nouvel ingrédient doit être connu des catalogues `BASES` et `SUPPLEMENTS`. Le Builder dépend donc de ces dictionnaires.

### Fabrique simple : créer les clients

**Le problème.** Il faut créer des clients avec une commande au hasard. Si le `random` est dispersé dans `main.py`, la création n'est pas réutilisable et les tests ne sont pas reproductibles.

**Pourquoi une fabrique simple.** `FabriqueClients.creer()` est la seule porte d'entrée pour créer un client. Elle utilise le Builder pour la commande, et le générateur de hasard est injecté : avec `random.Random(42)`, les tests obtiennent toujours les mêmes clients.

**Ce qu'il a coûté.** Pour ajouter des types de clients différents (pressé, habitué...), il faudrait faire évoluer la fabrique, par exemple vers une Factory Method.
