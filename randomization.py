# randomization.py — PRBS + dérivation de graines, V2.2
import hashlib

def prbs_sequence(seed=20261207, n_levels=20):
    # LFSR 5 bits, polynôme x^5 + x^2 + 1, premier bit 1
    # État initial : 1 0 0 0 1 (dérivé de la graine pour reproductibilité)
    # On génère n_levels bits. Niveau : 0 -> 0W, 1 -> 100W, tenu 10 pas chacun.
    state = 0b10001  # 17, 5 bits, premier bit 1
    # Mélange avec la graine pour éviter une séquence toujours identique si seed change
    state ^= (seed & 0b11111)
    if state == 0:
        state = 0b10001
    bits = []
    for _ in range(n_levels):
        # Bit de sortie = bit de poids faible
        out = state & 1
        bits.append(out)
        # Feedback : x^5 + x^2 + 1 -> nouveau bit = bit4 XOR bit1 (positions 4 et 1 en 0-index)
        # state bits : b4 b3 b2 b1 b0
        b4 = (state >> 4) & 1
        b1 = (state >> 1) & 1
        feedback = b4 ^ b1
        state = (state >> 1) | (feedback << 4)
    return bits

def derive_seed(base_seed, cellule, jour, lot):
    # seed = hash déterministe, consigné dans le manifeste
    # cellule = (c, o, i) ou tuple, jour = int, lot = int
    if isinstance(cellule, (list, tuple)):
        cell_str = "_".join(str(int(x)) for x in cellule)
    else:
        cell_str = str(cellule)
    key = f"{base_seed}_{cell_str}_{jour}_{lot}"
    h = hashlib.sha256(key.encode()).hexdigest()
    # Retourne un int < 2**31
    return int(h[:8], 16) % (2**31)