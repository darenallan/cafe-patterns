"""Tests du pattern Decorator : les boissons et leurs suppléments."""

from cafe.boissons import Cafe, Chantilly, CompositionBoisson, Epices, Lait, Miel, The


def test_une_boisson_simple_na_pas_de_supplement():
    boisson = Cafe()
    assert boisson.nom_base == "café"
    assert boisson.supplements == ()
    assert str(boisson) == "café"


def test_un_supplement_enveloppe_la_boisson():
    boisson = Miel(Cafe())
    assert boisson.nom_base == "café"
    assert boisson.supplements == ("miel",)


def test_on_peut_empiler_les_supplements():
    boisson = Chantilly(Miel(The()))
    assert boisson.ingredients() == ["thé", "miel", "chantilly"]
    assert str(boisson) == "thé + miel + chantilly"


def test_lordre_des_supplements_ne_compte_pas():
    assert Miel(Chantilly(Cafe())) == Chantilly(Miel(Cafe()))


def test_on_peut_exiger_le_meme_ordre():
    a = Miel(Chantilly(Cafe()))
    b = Chantilly(Miel(Cafe()))
    assert not a.correspond_a(b, respecter_ordre=True)
    assert a.correspond_a(a, respecter_ordre=True)


def test_une_base_differente_ne_correspond_pas():
    assert Miel(Cafe()) != Miel(Lait())


def test_un_supplement_en_trop_ne_correspond_pas():
    assert Miel(Cafe()) != Epices(Miel(Cafe()))


def test_comparaison_avec_une_composition():
    attendue = CompositionBoisson(base="lait", supplements=("épices",))
    assert Epices(Lait()).correspond_a(attendue)


def test_deux_boissons_egales_ont_le_meme_hash():
    # utile pour les mettre dans un set ou comme clé de dictionnaire
    assert hash(Miel(Chantilly(Cafe()))) == hash(Chantilly(Miel(Cafe())))
