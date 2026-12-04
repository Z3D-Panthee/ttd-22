def prbs_sequence(seed=20261207, n_levels=20):
    # LFSR 5 bits, polynôme x^5 + x^2 + 1, premier bit 1
    # Retourne liste de 0/1, longueur 20
    # Niveau : 0 -> 0W, 1 -> 100W, tenu 10 pas chacun

def derive_seed(base_seed, cellule, jour, lot):
    # seed = hash déterministe, ex: base + cellule*1000 + jour*100 + lot
    # Doit être consigné dans le manifeste
