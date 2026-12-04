# generator.py — Générateur thermique V2.2
import config as C

A = C.A
K_TH = C.K_TH
BETA = C.BETA
T_CIBLE = C.T_CIBLE

def step(T, P_appliquee, Ta, eps_prime, dt=1.0):
    # T_{t+1} = T + dt*[a*P - kth*(T-Ta) + eps']
    return T + dt * (A * P_appliquee - K_TH * (T - Ta) + eps_prime)

def step_with_interaction(T, P_appliquee, Ta, eps_prime, z_norm, dt=1.0):
    # Générateur B : + beta * P * z_norm dans le crochet
    return T + dt * (A * P_appliquee - K_TH * (T - Ta) + eps_prime + BETA * P_appliquee * z_norm)

def x_from_T(T):
    return T_CIBLE - T

def z_update(z, x, dt):
    return z + x * dt