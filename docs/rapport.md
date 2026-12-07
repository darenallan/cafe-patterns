## Partie B : les clients et le comptoir

### State : l'humeur du client (`cafe/clients.py`)

**Le problème.** Un client ne réagit pas de la même façon selon le moment. Content, il laisse un pourboire. Impatient, il paie sans pourboire. Parti, on ne peut plus le servir. Servi, l'attente ne le concerne plus. Avec des `if self.humeur == ...` dans chaque méthode de `Client`, chaque nouvelle humeur aurait obligé à modifier toutes ces méthodes.

**Pourquoi State.** Chaque humeur devient une classe (`EtatContent`, `EtatImpatient`, `EtatServi`, `EtatParti`) qui sait quoi faire quand le client attend ou reçoit une boisson, et vers quel état passer ensuite. Le `Client` garde son état actuel et lui délègue `attendre()` et `recevoir()`. Ajouter une humeur, par exemple « ravi » avec un gros pourboire, revient à écrire une nouvelle classe : c'est le principe ouvert/fermé.

**Ce qu'il a coûté.** Il y a plus de classes pour un comportement qui tiendrait en quelques `if`. Les règles de passage d'un état à l'autre sont aussi réparties dans plusieurs classes, donc il faut le schéma pour voir le cycle complet. Pour éviter de dupliquer le code entre Content et Impatient, nous avons ajouté une classe de base commune, `_EtatEnAttente`.

### Observer : le comptoir prévient le reste du jeu (`cafe/comptoir.py`)

**Le problème.** Quand un client est servi, reçoit une mauvaise boisson ou part, plusieurs parties du jeu doivent réagir : le score, les messages à l'écran, et plus tard peut-être des sons ou des succès. Si le `Comptoir` appelait directement chacune d'elles, il dépendrait de tout le jeu et deviendrait une classe dieu.

**Pourquoi Observer.** Le `Comptoir` garde une liste d'objets `ObservateurComptoir` et leur envoie `notifier(evenement, client)`. La `Caisse` compte les points et le `Journal` écrit les messages, sans que le comptoir les connaisse. Une nouvelle réaction s'ajoute avec `abonner()`, sans modifier le comptoir. Le `Journal` reçoit sa fonction d'écriture par injection (`print` par défaut), ce qui permet de le tester sans affichage.

**Ce qu'il a coûté.** Le déroulement est moins visible : en lisant `servir()`, on ne voit pas directement qui réagit. Les événements sont des chaînes de caractères, donc une faute de frappe ne serait pas détectée par Python. Nous les avons regroupées dans des constantes (`CLIENT_SERVI`, etc.) pour limiter ce risque.
