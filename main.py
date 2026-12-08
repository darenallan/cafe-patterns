"""Café Patterns : point d'entrée du jeu (dans le terminal).

Ce fichier ne contient pas de règle du jeu : il assemble les objets
(injection des dépendances) puis fait tourner la boucle de tours.

    python main.py
"""

from cafe.boissons import BASES, SUPPLEMENTS
from cafe.comptoir import Caisse, Comptoir, Journal
from cafe.fabriques import BoissonBuilder, FabriqueClients
from cafe.services import ScoreAvecBonus

NB_CLIENTS = 10  # une partie = 10 clients


def afficher_file(comptoir: Comptoir) -> None:
    print("\n--- File d'attente ---")
    for i, client in enumerate(comptoir.clients_en_attente):
        devant = ">>" if i == 0 else "  "
        print(f"{devant} {client.nom:<7} veut : {str(client.commande):<28}"
              f" [{client.humeur}, patience {client.patience}]")


def main() -> None:
    # 1. On assemble le jeu : le comptoir et ses observateurs (Observer),
    #    la caisse et sa stratégie de score (Strategy), la fabrique de clients.
    comptoir = Comptoir()
    caisse = Caisse(ScoreAvecBonus())
    comptoir.abonner(caisse)
    comptoir.abonner(Journal())
    fabrique = FabriqueClients()

    print("Bienvenue au Café Patterns ! Tu es le barista.")
    print(f"Bases : {', '.join(BASES)}   |   Suppléments : {', '.join(SUPPLEMENTS)}")
    print("Tape ta préparation, ex. « café miel chantilly » (q pour quitter).")

    # 2. La boucle de jeu : un nouveau client par tour tant qu'il en reste.
    restants = NB_CLIENTS
    while restants > 0 or comptoir.client_actuel is not None:
        if restants > 0:
            comptoir.accueillir(fabrique.creer())
            restants -= 1

        afficher_file(comptoir)
        try:
            saisie = input("\nTa préparation > ")
        except EOFError:
            break
        if saisie.strip().lower() == "q":
            break

        # Le Builder transforme le texte en vraie boisson (Decorator).
        try:
            boisson = BoissonBuilder.depuis_texte(saisie)
        except ValueError as erreur:
            print(f"Oups : {erreur}")
        else:
            comptoir.servir(boisson)

        # Le tour se termine : les clients qui attendent perdent patience (State).
        comptoir.faire_patienter()

    # 3. Fin de partie
    print("\n=== Fin de la journée ===")
    print(f"Clients servis : {caisse.clients_servis}  |  perdus : {caisse.clients_perdus}")
    print(f"Score : {caisse.points} points")


if __name__ == "__main__":
    main()
