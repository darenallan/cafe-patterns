"""Café Patterns : interface graphique avec pygame.

Les clients entrent dans la salle, font la queue devant le comptoir et
montrent leur commande dans une bulle. On compose la boisson avec les
boutons puis on clique sur « Servir ». La patience se compte en secondes.

Aucune règle du jeu ici : on réutilise Comptoir, Caisse, Journal, Builder...
Ce fichier ne fait que l'affichage, les animations et le temps réel.

    python interface.py
"""

import math
import random
from pathlib import Path

import pygame

from cafe.clients import Client
from cafe.comptoir import Caisse, Comptoir, Journal
from cafe.boissons import BASES, SUPPLEMENTS
from cafe.fabriques import BoissonBuilder, FabriqueClients
from cafe.services import ScoreAvecBonus

# --- Réglages du jeu --------------------------------------------------------
NB_CLIENTS = 10
PATIENCE_MIN, PATIENCE_MAX = 10, 15   # en secondes : 1 point de patience = 1 seconde
FILE_MAX = 4                          # pas plus de 4 clients dans la salle à la fois
DELAI_ARRIVEE = (3.0, 6.0)            # secondes entre deux arrivées
VITESSE = 170                         # vitesse de marche, en pixels par seconde

LARGEUR, HAUTEUR = 800, 600

# --- Couleurs ---------------------------------------------------------------
FOND = (245, 235, 220)
TEXTE = (40, 30, 20)
OMBRE = (125, 85, 55)
BANDEAU = (45, 30, 25)
BOUTON = (120, 80, 50)
BOUTON_TEXTE = (255, 255, 255)
PANNEAU = (95, 65, 40)
VERT, ORANGE, ROUGE = (70, 170, 80), (230, 150, 30), (210, 60, 50)

# --- Positions dans la salle ------------------------------------------------
PORTE = (735, 254)          # devant la porte du fond : les clients entrent et sortent là
BARISTA = (170, 112)        # tête de la barista, derrière le comptoir


def place(i):
    """Position (aux pieds) du i-ème client de la file. 0 = devant le comptoir."""
    return (130 + i * 100, 385)


# --- Icônes (assets/) -------------------------------------------------------
DOSSIER_ASSETS = Path(__file__).parent / "assets"
FICHIERS_ICONES = {
    "café": "cafe", "thé": "the", "lait": "lait",
    "miel": "miel", "épices": "epices", "chantilly": "chantilly",
}
DOSSIER_SPRITES = DOSSIER_ASSETS / "personnages"
NB_MODELES = 5  # client0 à client4
# Images de chaque animation, et de combien la tête monte/descend sur chacune
ANIMATIONS = {"marche_content": 4, "marche_fache": 4, "attente": 2, "impatient": 2}
MONTEE = [0, 2, 0, 2]  # sur les images de marche 1 et 3, le corps monte de 2 px
SPRITES = []   # SPRITES[modele]["marche"] = [image0, image1, ...]
BARISTA_IMAGES = {}
DECOR = {}     # "fond" (mur, étagères, sol...) et "comptoir" (devant la barista)

ICONES = {}    # 48 px, pour les boutons
PETITES = {}   # 24 px, pour les bulles
MOYENNES = {}  # 32 px, pour la préparation sur le comptoir


def charger_icones():
    """Charge les PNG d'assets/. Une icône absente est simplement ignorée."""
    for nom, fichier in FICHIERS_ICONES.items():
        chemin = DOSSIER_ASSETS / f"{fichier}.png"
        if chemin.exists():
            image = pygame.image.load(chemin).convert_alpha()
            ICONES[nom] = image
            PETITES[nom] = pygame.transform.smoothscale(image, (24, 24))
            MOYENNES[nom] = pygame.transform.smoothscale(image, (32, 32))

    def charger(nom):
        return pygame.image.load(DOSSIER_SPRITES / f"{nom}.png").convert_alpha()

    for n in range(NB_MODELES):
        SPRITES.append({anim: [charger(f"client{n}_{anim}{i}") for i in range(nb)]
                        for anim, nb in ANIMATIONS.items()})
    BARISTA_IMAGES["repos"] = [charger("barista_repos0"), charger("barista_repos1")]
    BARISTA_IMAGES["sert"] = charger("barista_sert")
    for nom in ("fond", "comptoir"):
        DECOR[nom] = pygame.image.load(DOSSIER_ASSETS / "decor" / f"{nom}.png").convert_alpha()


# --- Un client dessiné dans la salle ----------------------------------------
class Personnage:
    """La partie visible d'un Client : sa position, sa marche, ses réactions."""

    def __init__(self, client):
        self.client = client
        self.x, self.y = PORTE
        self.cible = PORTE
        self.etat = "entre"      # entre -> attend -> part
        self.minuteur = 0.0      # durée d'affichage de la bulle « Merci ! »
        self.refus = 0.0         # durée d'affichage du ✗ après une mauvaise boisson
        self.pas = 0.0           # avance de l'animation de marche
        self.modele = random.randrange(NB_MODELES)
        self.decalage = random.random()  # pour que tout le monde ne bouge pas en même temps

    def arrive(self):
        return math.dist((self.x, self.y), self.cible) < 1

    def avancer(self, dt):
        dx, dy = self.cible[0] - self.x, self.cible[1] - self.y
        distance = math.hypot(dx, dy)
        if distance < 1:
            self.x, self.y = self.cible
            return
        pas = min(distance, VITESSE * dt)
        self.x += dx / distance * pas
        self.y += dy / distance * pas
        self.pas += dt


# --- L'état de la partie ----------------------------------------------------
class Jeu:
    def __init__(self):
        self.messages = []
        self.comptoir = Comptoir()
        self.caisse = Caisse(ScoreAvecBonus())
        self.comptoir.abonner(self.caisse)                    # Observer : le score
        self.comptoir.abonner(Journal(self.messages.append))  # Observer : les messages
        self.fabrique = FabriqueClients()

        self.personnages = []   # tous les clients visibles dans la salle
        self.entrants = []      # ceux qui marchent vers la file (pas encore au comptoir)
        self.a_venir = NB_CLIENTS
        self.prochain = 0.5     # secondes avant la prochaine arrivée
        self.secondes = 0.0     # temps écoulé depuis la dernière perte de patience
        self.temps = 0.0        # temps total, pour faire tourner les animations
        self.tasses = []        # tasses en train de voler vers un client
        self.base = None
        self.supplements = []
        self.fini = False

    # --- création d'un client avec une patience en secondes
    def creer_client(self):
        nom = random.choice(FabriqueClients.PRENOMS)
        commande = self.fabrique.creer_commande()  # Builder + Decorator
        return Client(nom, commande, patience=random.randint(PATIENCE_MIN, PATIENCE_MAX))

    def personnage_de(self, client):
        for p in self.personnages:
            if p.client is client:
                return p
        return None

    # --- appelé à chaque image avec le temps écoulé (dt, en secondes)
    def mettre_a_jour(self, dt):
        if self.fini:
            return
        self.temps += dt

        # 1. Un nouveau client entre de temps en temps.
        self.prochain -= dt
        dans_la_salle = len(self.comptoir.clients_en_attente) + len(self.entrants)
        if self.a_venir > 0 and self.prochain <= 0 and dans_la_salle < FILE_MAX:
            p = Personnage(self.creer_client())
            # un modèle qui n'est pas déjà dans la salle (5 modèles, 4 clients max)
            presents = {autre.modele for autre in self.personnages}
            p.modele = random.choice([n for n in range(NB_MODELES) if n not in presents] or [p.modele])
            self.personnages.append(p)
            self.entrants.append(p)
            self.a_venir -= 1
            self.prochain = random.uniform(*DELAI_ARRIVEE)

        # 2. Chaque seconde, les clients de la file perdent 1 point de patience (State).
        self.secondes += dt
        while self.secondes >= 1:
            self.secondes -= 1
            self.comptoir.faire_patienter()

        # 3. Chacun se dirige vers sa place dans la file.
        file = self.comptoir.clients_en_attente
        for i, client in enumerate(file):
            self.personnage_de(client).cible = place(i)
        for j, p in enumerate(self.entrants):
            p.cible = place(len(file) + j)

        # Arrivé à sa place, le client rejoint la file du comptoir (dans l'ordre d'arrivée).
        while self.entrants and self.entrants[0].arrive():
            p = self.entrants.pop(0)
            p.etat = "attend"
            self.comptoir.accueillir(p.client)

        # 4. Les clients servis ou partis quittent la salle.
        for p in self.personnages:
            if p.etat == "attend" and p.client.a_fini:
                p.etat = "part"
                p.cible = PORTE
                p.minuteur = 1.2
            p.minuteur = max(0.0, p.minuteur - dt)
            p.refus = max(0.0, p.refus - dt)
            p.avancer(dt)
        self.personnages = [p for p in self.personnages
                            if not (p.etat == "part" and p.arrive())]

        # 5. Les tasses volent pendant 0,4 seconde.
        for tasse in self.tasses:
            tasse["t"] += dt / 0.4
        self.tasses = [t for t in self.tasses if t["t"] < 1]

        if self.a_venir == 0 and not self.personnages:
            self.fini = True

    # --- la préparation du barista
    def vider(self):
        self.base = None
        self.supplements = []

    def servir(self):
        client = self.comptoir.client_actuel
        if client is None:
            self.messages.append("Personne au comptoir pour l'instant.")
            return
        if self.base is None:
            self.messages.append("Oups : choisis d'abord une base (café, thé ou lait).")
            return
        try:
            builder = BoissonBuilder().base(self.base)
            for nom in self.supplements:
                builder.ajouter(nom)
            boisson = builder.construire()
        except ValueError as erreur:
            self.messages.append(f"Oups : {erreur}")
            return

        perso = self.personnage_de(client)
        if self.comptoir.servir(boisson):
            # la tasse vole du barista jusqu'au client
            self.tasses.append({"de": (BARISTA[0] + 40, BARISTA[1] + 22),
                                "perso": perso, "icone": boisson.nom_base, "t": 0.0})
        else:
            perso.refus = 1.0
        self.vider()


# --- Dessin -----------------------------------------------------------------
class Bouton:
    def __init__(self, texte, x, y, largeur=130, hauteur=56):
        self.texte = texte
        self.rect = pygame.Rect(x, y, largeur, hauteur)

    def dessiner(self, ecran, police):
        pygame.draw.rect(ecran, BOUTON, self.rect, border_radius=8)
        image = police.render(self.texte, True, BOUTON_TEXTE)
        icone = ICONES.get(self.texte)
        if icone is None:
            ecran.blit(image, image.get_rect(center=self.rect.center))
        else:  # icône sur un carré clair à gauche, texte à droite
            case = pygame.Rect(self.rect.x + 4, self.rect.y + 4, 48, 48)
            pygame.draw.rect(ecran, FOND, case, border_radius=6)
            ecran.blit(icone, case)
            ecran.blit(image, image.get_rect(midleft=(self.rect.x + 58, self.rect.centery)))

    def clique(self, position):
        return self.rect.collidepoint(position)


def ecrire(ecran, police, texte, x, y, couleur=TEXTE):
    ecran.blit(police.render(texte, True, couleur), (x, y))


def bulle(ecran, x, bas, largeur, hauteur=34):
    """Dessine une bulle blanche centrée sur x, dont la pointe touche `bas`."""
    rect = pygame.Rect(x - largeur // 2, bas - hauteur - 8, largeur, hauteur)
    pointe = [(x - 6, rect.bottom - 2), (x + 6, rect.bottom - 2), (x, bas)]
    pygame.draw.polygon(ecran, (255, 255, 255), pointe)
    pygame.draw.rect(ecran, (255, 255, 255), rect, border_radius=10)
    pygame.draw.rect(ecran, (120, 110, 100), rect, 2, border_radius=10)
    return rect


def dessiner_salle(ecran, jeu):
    """Trois couches : le fond (mur, étagères, sol), la barista, puis le comptoir devant elle."""
    ecran.blit(DECOR["fond"], (0, 50))
    if jeu.tasses:  # elle tend le plateau quand elle sert
        image = BARISTA_IMAGES["sert"]
    else:           # sinon elle respire doucement
        image = BARISTA_IMAGES["repos"][int(jeu.temps * 2) % 2]
    ecran.blit(image, (BARISTA[0] - 40, BARISTA[1] - 34))
    ecran.blit(DECOR["comptoir"], (20, 128))


def dessiner_preparation(ecran, jeu, petite):
    """Encadré en bas à droite : la boisson en cours de préparation."""
    cadre = pygame.Rect(625, 452, 160, 118)
    pygame.draw.rect(ecran, FOND, cadre, border_radius=8)
    pygame.draw.rect(ecran, BANDEAU, cadre, 2, border_radius=8)
    ecrire(ecran, petite, "Ta préparation", 640, 460)
    if jeu.base is None:
        ecrire(ecran, petite, "(choisis une base)", 640, 500, (140, 120, 100))
    else:
        for i, nom in enumerate([jeu.base, *jeu.supplements]):
            if nom in MOYENNES:
                ecran.blit(MOYENNES[nom], (636 + (i % 4) * 36, 488 + (i // 4) * 36))


def dessiner_personnage(ecran, jeu, p, petite):
    x, y = int(p.x), int(p.y)
    # Choix de l'animation selon l'humeur (pattern State), puis de l'image selon le temps
    rebond = 0
    if not p.arrive():
        anim = "marche_fache" if p.client.est_parti else "marche_content"
        i = int(p.pas * 8) % 4                                     # 8 images par seconde
        rebond = MONTEE[i]
    elif p.client.humeur == "impatient":
        anim, i = "impatient", int((jeu.temps + p.decalage) * 4) % 2  # le pied tape vite
    else:
        anim, i = "attente", int((jeu.temps + p.decalage) * 2) % 2    # il respire
    image = SPRITES[p.modele][anim][i]

    pygame.draw.ellipse(ecran, OMBRE, (x - 20, y - 6, 40, 12))
    ecran.blit(image, image.get_rect(midbottom=(x, y)))
    tx, ty = x, y - 102 - rebond  # centre de la tête

    # un client servi repart avec sa tasse
    tasse_en_vol = any(t["perso"] is p for t in jeu.tasses)
    if p.client.est_servi and not tasse_en_vol:
        icone = PETITES.get(p.client.commande.nom_base)
        if icone:
            ecran.blit(icone, (x + 8, y - 64 - rebond))

    haut = ty - 30  # au-dessus des cheveux
    if p.etat == "attend":
        # barre de patience qui descend en continu
        reste = max(0.0, p.client.patience - jeu.secondes) / p.client.patience_max
        couleur = VERT if reste > 0.5 else ORANGE if reste > 0.25 else ROUGE
        pygame.draw.rect(ecran, (90, 80, 70), (tx - 21, haut - 9, 42, 8), border_radius=3)
        pygame.draw.rect(ecran, couleur, (tx - 20, haut - 8, int(40 * reste), 6), border_radius=3)
        if p.refus > 0:  # mauvaise boisson : un ✗ rouge
            rect = bulle(ecran, tx, haut - 12, 44)
            c = rect.center
            pygame.draw.line(ecran, ROUGE, (c[0] - 8, c[1] - 8), (c[0] + 8, c[1] + 8), 4)
            pygame.draw.line(ecran, ROUGE, (c[0] + 8, c[1] - 8), (c[0] - 8, c[1] + 8), 4)
        else:  # la commande en icônes
            ingredients = p.client.commande.ingredients()
            rect = bulle(ecran, tx, haut - 12, 10 + 28 * len(ingredients))
            for i, nom in enumerate(ingredients):
                if nom in PETITES:
                    ecran.blit(PETITES[nom], (rect.x + 6 + i * 28, rect.y + 5))
    elif p.client.est_servi and p.minuteur > 0:
        rect = bulle(ecran, tx, haut, 76)
        image = petite.render("Merci !", True, VERT)
        ecran.blit(image, image.get_rect(center=rect.center))
    elif p.etat == "part" and p.client.est_parti:
        rect = bulle(ecran, tx, haut, 60)
        image = petite.render("Grr !", True, ROUGE)
        ecran.blit(image, image.get_rect(center=rect.center))


def dessiner(ecran, jeu, boutons, police, grande, petite):
    ecran.fill(FOND)

    if jeu.fini:
        lignes = [
            (grande, "Fin de la journée !", 200),
            (police, f"Servis : {jeu.caisse.clients_servis}   Perdus : {jeu.caisse.clients_perdus}", 260),
            (police, f"Score : {jeu.caisse.points} points", 290),
            (police, "R pour rejouer, Échap pour quitter", 350),
        ]
        for fonte, texte, y in lignes:
            image = fonte.render(texte, True, TEXTE)
            ecran.blit(image, image.get_rect(centerx=LARGEUR // 2, y=y))
        return

    # Bandeau du haut
    pygame.draw.rect(ecran, BANDEAU, (0, 0, LARGEUR, 50))
    ecrire(ecran, grande, "Café Patterns", 20, 8, FOND)
    ecrire(ecran, police, f"Score : {jeu.caisse.points}    Servis : {jeu.caisse.clients_servis}"
                          f"    Perdus : {jeu.caisse.clients_perdus}    À venir : {jeu.a_venir}",
           300, 16, FOND)

    # La salle et les clients (du fond vers l'avant)
    dessiner_salle(ecran, jeu)
    for p in sorted(jeu.personnages, key=lambda p: p.y):
        dessiner_personnage(ecran, jeu, p, petite)

    # Les tasses qui volent (petit arc de cercle)
    for tasse in jeu.tasses:
        t = tasse["t"]
        (x0, y0), perso = tasse["de"], tasse["perso"]
        x1, y1 = perso.x + 18, perso.y - 40
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t - math.sin(math.pi * t) * 40
        icone = MOYENNES.get(tasse["icone"])
        if icone:
            ecran.blit(icone, icone.get_rect(center=(int(x), int(y))))

    # Panneau du bas : boutons et dernier message du journal
    pygame.draw.rect(ecran, PANNEAU, (0, 440, LARGEUR, 160))
    for bouton in boutons:
        bouton.dessiner(ecran, police)
    dessiner_preparation(ecran, jeu, petite)
    if jeu.messages:
        ecrire(ecran, petite, jeu.messages[-1], 20, 577, FOND)


def main():
    pygame.init()
    ecran = pygame.display.set_mode((LARGEUR, HAUTEUR))
    pygame.display.set_caption("Café Patterns")
    police = pygame.font.SysFont("arial", 18)
    grande = pygame.font.SysFont("arial", 28, bold=True)
    petite = pygame.font.SysFont("arial", 15, bold=True)
    charger_icones()

    # Boutons : bases sur une ligne, suppléments sur la suivante, actions à droite
    boutons_bases = [Bouton(nom, 20 + i * 140, 452) for i, nom in enumerate(BASES)]
    boutons_supps = [Bouton(nom, 20 + i * 140, 514) for i, nom in enumerate(SUPPLEMENTS)]
    bouton_vider = Bouton("Vider", 460, 452, largeur=150)
    bouton_servir = Bouton("Servir", 460, 514, largeur=150)
    boutons = [*boutons_bases, *boutons_supps, bouton_vider, bouton_servir]

    jeu = Jeu()
    horloge = pygame.time.Clock()

    while True:
        dt = horloge.tick(60) / 1000  # secondes écoulées depuis l'image précédente
        for evenement in pygame.event.get():
            if evenement.type == pygame.QUIT:
                pygame.quit()
                return
            if evenement.type == pygame.KEYDOWN:
                if evenement.key == pygame.K_ESCAPE:
                    pygame.quit()
                    return
                if evenement.key == pygame.K_r and jeu.fini:
                    jeu = Jeu()
            if evenement.type == pygame.MOUSEBUTTONDOWN and not jeu.fini:
                for bouton in boutons_bases:
                    if bouton.clique(evenement.pos):
                        jeu.base = bouton.texte
                for bouton in boutons_supps:
                    if bouton.clique(evenement.pos):
                        jeu.supplements.append(bouton.texte)
                if bouton_vider.clique(evenement.pos):
                    jeu.vider()
                if bouton_servir.clique(evenement.pos):
                    jeu.servir()

        jeu.mettre_a_jour(dt)
        dessiner(ecran, jeu, boutons, police, grande, petite)
        pygame.display.flip()


if __name__ == "__main__":
    main()
