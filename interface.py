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
MUR = (205, 160, 120)
SOL = (238, 222, 196)
SOL_LIGNE = (225, 205, 175)
OMBRE = (210, 190, 160)
BOIS = (140, 90, 55)
BOIS_CLAIR = (175, 120, 75)
BOUTON = (120, 80, 50)
BOUTON_TEXTE = (255, 255, 255)
PANNEAU = (95, 65, 40)
VERT, ORANGE, ROUGE = (70, 170, 80), (230, 150, 30), (210, 60, 50)
PEAUX = [(255, 220, 185), (230, 180, 140), (190, 130, 90), (140, 95, 60)]
HABITS = [(70, 130, 200), (200, 80, 90), (90, 170, 120), (160, 100, 190), (230, 170, 50)]
CHEVEUX = [(50, 35, 25), (120, 70, 30), (230, 200, 120), (30, 30, 30), (170, 60, 30)]

# --- Positions dans la salle ------------------------------------------------
PORTE = (750, 415)          # là où les clients entrent et sortent
BARISTA = (170, 105)        # tête du barista, derrière le comptoir


def place(i):
    """Position (aux pieds) du i-ème client de la file. 0 = devant le comptoir."""
    return (130 + i * 100, 335)


# --- Icônes (assets/) -------------------------------------------------------
DOSSIER_ASSETS = Path(__file__).parent / "assets"
FICHIERS_ICONES = {
    "café": "cafe", "thé": "the", "lait": "lait",
    "miel": "miel", "épices": "epices", "chantilly": "chantilly",
}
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
        self.peau = random.choice(PEAUX)
        self.habit = random.choice(HABITS)
        self.cheveux = random.choice(CHEVEUX)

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

        # 1. Un nouveau client entre de temps en temps.
        self.prochain -= dt
        dans_la_salle = len(self.comptoir.clients_en_attente) + len(self.entrants)
        if self.a_venir > 0 and self.prochain <= 0 and dans_la_salle < FILE_MAX:
            p = Personnage(self.creer_client())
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
            self.tasses.append({"de": (BARISTA[0] + 20, BARISTA[1] + 40),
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


def dessiner_salle(ecran, jeu, petite):
    # mur, sol carrelé, porte
    pygame.draw.rect(ecran, MUR, (0, 50, LARGEUR, 80))
    pygame.draw.rect(ecran, SOL, (0, 130, LARGEUR, 310))
    for x in range(0, LARGEUR, 50):
        pygame.draw.line(ecran, SOL_LIGNE, (x, 130), (x, 440))
    for y in range(130, 440, 50):
        pygame.draw.line(ecran, SOL_LIGNE, (0, y), (LARGEUR, y))
    pygame.draw.rect(ecran, BOIS, (715, 290, 70, 135), border_top_left_radius=8,
                     border_top_right_radius=8)
    pygame.draw.circle(ecran, (230, 200, 90), (730, 360), 5)

    # le barista, derrière le comptoir
    bx, by = BARISTA
    pygame.draw.rect(ecran, (60, 60, 70), (bx - 18, by + 12, 36, 40), border_radius=10)
    pygame.draw.rect(ecran, (250, 250, 250), (bx - 11, by + 20, 22, 32))   # tablier
    pygame.draw.circle(ecran, PEAUX[1], (bx, by), 15)
    pygame.draw.circle(ecran, (40, 30, 25), (bx, by), 15, draw_top_left=True, draw_top_right=True)
    pygame.draw.circle(ecran, TEXTE, (bx - 5, by - 2), 2)
    pygame.draw.circle(ecran, TEXTE, (bx + 5, by - 2), 2)
    pygame.draw.arc(ecran, TEXTE, (bx - 6, by + 1, 12, 9), math.pi, 2 * math.pi, 2)

    # le comptoir, avec la préparation en cours posée dessus
    pygame.draw.rect(ecran, BOIS, (40, 145, 460, 55), border_radius=6)
    pygame.draw.rect(ecran, BOIS_CLAIR, (40, 145, 460, 12), border_radius=6)
    if jeu.base is None:
        ecrire(ecran, petite, "Compose la boisson avec les boutons", 220, 168, FOND)
    else:
        for i, nom in enumerate([jeu.base, *jeu.supplements]):
            if nom in MOYENNES:
                ecran.blit(MOYENNES[nom], (220 + i * 36, 158))


def dessiner_personnage(ecran, jeu, p, petite):
    x, y = int(p.x), int(p.y)
    marche = not p.arrive()
    balance = math.sin(p.pas * 12) * 5 if marche else 0
    rebond = int(abs(math.sin(p.pas * 12)) * 3) if marche else 0

    # ombre, jambes, corps, tête
    pygame.draw.ellipse(ecran, OMBRE, (x - 18, y - 6, 36, 12))
    pygame.draw.line(ecran, (60, 55, 70), (x - 6, y - 20), (x - 6 - balance, y - 2), 6)
    pygame.draw.line(ecran, (60, 55, 70), (x + 6, y - 20), (x + 6 + balance, y - 2), 6)
    pygame.draw.rect(ecran, p.habit, (x - 16, y - 54 - rebond, 32, 36), border_radius=10)
    tx, ty = x, y - 68 - rebond
    pygame.draw.circle(ecran, p.peau, (tx, ty), 15)
    pygame.draw.circle(ecran, p.cheveux, (tx, ty), 15, draw_top_left=True, draw_top_right=True)
    pygame.draw.circle(ecran, TEXTE, (tx - 5, ty - 2), 2)
    pygame.draw.circle(ecran, TEXTE, (tx + 5, ty - 2), 2)

    # la bouche suit l'humeur (pattern State)
    humeur = p.client.humeur
    if humeur in ("content", "servi"):
        pygame.draw.arc(ecran, TEXTE, (tx - 6, ty + 1, 12, 9), math.pi, 2 * math.pi, 2)
    elif humeur == "impatient":
        pygame.draw.line(ecran, TEXTE, (tx - 5, ty + 8), (tx + 5, ty + 7), 2)
    else:  # parti
        pygame.draw.arc(ecran, TEXTE, (tx - 6, ty + 6, 12, 8), 0, math.pi, 2)

    # un client servi repart avec sa tasse
    tasse_en_vol = any(t["perso"] is p for t in jeu.tasses)
    if p.client.est_servi and not tasse_en_vol:
        icone = PETITES.get(p.client.commande.nom_base)
        if icone:
            ecran.blit(icone, (x + 10, y - 48 - rebond))

    haut = ty - 18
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

    # En-tête
    ecrire(ecran, grande, "Café Patterns", 20, 10)
    ecrire(ecran, police, f"Score : {jeu.caisse.points}    Servis : {jeu.caisse.clients_servis}"
                          f"    Perdus : {jeu.caisse.clients_perdus}    À venir : {jeu.a_venir}",
           300, 18)

    # La salle et les clients (du fond vers l'avant)
    dessiner_salle(ecran, jeu, petite)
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
