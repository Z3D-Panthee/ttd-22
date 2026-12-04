# Théorie de la Triade Dynamique — TTD V2.2

**Étape A — Modèle thermique synthétique, identification, prédiction et régulation**

* **Version :** V2.2 — Consolidation méthodologique
* **Date de préparation :** 4 décembre 2026
* **Statut :** Document consolidé soumis à audit final avant signature
* **Nature :** Simulation numérique contrôlée

> La structure est définie avant l'observation des résultats.
> Les résultats ne déterminent pas rétroactivement les règles de l'expérience.
> La conclusion doit suivre les données, et non les attentes.
> La science ne se discute pas, elle se mesure.

---

## 1. Objet

Examiner, dans un modèle thermique synthétique, la pertinence d'une architecture fonctionnelle organisée autour de trois opérateurs :

* **$\mathcal{F}_1$** : génération de la commande
* **$\mathcal{F}_2$** : évolution dynamique du système
* **$\mathcal{F}_3$** : évolution de la mémoire intégrée

Composition :

$$\mathcal{F}_1 \to \mathcal{F}_2 \to \mathcal{F}_3$$

Trois questions indépendantes :

1. Présence d'effets factoriels et d'une éventuelle interaction d'ordre trois $\mathcal{T}_3$
2. Qualité prédictive des modèles identifiés
3. Performance des contrôleurs en boucle fermée

Cette étude ne prétend pas démontrer l'universalité physique de la TTD. Elle évalue des hypothèses définies dans un système synthétique particulier. Les résultats de simulation ne constituent pas une validation expérimentale physique.

---

## 2. Système

Température cible :

$$T_{\mathrm{cible}} = 40{,}0\,^\circ\mathrm{C}$$

Erreur thermique, convention verrouillée :

$$x_t = T_{\mathrm{cible}} - T_t$$

* $x_t > 0$ : température inférieure à la cible
* $x_t < 0$ : température supérieure à la cible

Mémoire intégrée :

$$z_{t+1} = z_t + x_t \Delta t, \qquad z_{\mathrm{norm}} = \frac{z_t}{200{,}0}$$

La mémoire n'est pas remise à zéro au début de la phase de mesure. Elle est initialisée à zéro au début du conditionnement.

### Deux horloges distinctes

* **Horloge de mesure :** $\Delta t_{\mathrm{mesure}} = 1{,}0\,\mathrm{s}$, $200$ pas par trajectoire
* **Horloge de conditionnement :** $\Delta t_{\mathrm{cond}} = 0{,}1\,\mathrm{s}$, uniquement pour $I_0$ / $I_1$

Pendant le conditionnement :

$$z_{k+1} = z_k + x_k \Delta t_{\mathrm{cond}}$$

$z_0$ est la mémoire mesurée au début de la phase expérimentale ($z_0 = z_{N_{\mathrm{cond}}}$).

### Générateur thermique

$$T_{t+1} = T_t + \Delta t \left[ a P_{\mathrm{appliqu\acute{e}e},t} - k_{\mathrm{th}}(T_t - T_a) + \varepsilon'_t \right]$$

* $a = 0{,}02$
* $k_{\mathrm{th}} = 0{,}01$
* $\Delta t = 1{,}0\,\mathrm{s}$

### Générateur B, avec interaction

$$T_{t+1} = T_t + \Delta t \left[ a P_{\mathrm{appliqu\acute{e}e},t} - k_{\mathrm{th}}(T_t - T_a) + \varepsilon'_t + \beta P_{\mathrm{appliqu\acute{e}e},t}\, z_{\mathrm{norm}} \right]$$

* $\beta = 0{,}0005$, fixé avant exécution

**Règle verrouillée :** la présence de $\beta \ne 0$ ne constitue pas une preuve de $\mathcal{T}_3 \ne 0$. L'interaction factorielle sera mesurée indépendamment.

---

## 3. Commande et saturation physique

Consigne et puissance appliquée sont deux grandeurs distinctes.

Contraintes :

* **K1 :** $P_{\max} = 100\,\mathrm{W}$, $\kappa_{\mathrm{code}} = 0$
* **K2 :** $P_{\max} = 50\,\mathrm{W}$, $\kappa_{\mathrm{code}} = 1$

Puissance appliquée, pour tous les modèles, sans exception :

$$P_{\mathrm{appliqu\acute{e}e},t} = \min\!\left(\max\!\left(P_{\mathrm{consigne},t},\, 0\right),\, P_{\max}(\kappa_t)\right)$$

Les deux valeurs `P_consigne` et `P_appliquée` doivent être conservées dans les fichiers.

---

## 4. Conditionnement $I_0$ / $I_1$

### $I_0$ — Ambiant

$$\Delta = \vert{}T_{\mathrm{cible}} - T_a\vert{}$$

$$T_{\mathrm{cond},I_0} = \begin{cases} 2{,}0\,\mathrm{s} & \text{si } \Delta = 0, \\ \max\!\left(0{,}5,\, \min\!\left(2{,}0,\, \dfrac{45}{\Delta}\right)\right) & \text{sinon,} \end{cases} \qquad N_{\mathrm{cond}} = \mathrm{round}\!\left(\frac{T_{\mathrm{cond},I_0}}{0{,}1}\right)$$

* **Admissibilité :** $\vert{}z_0\vert{} < 50$

### $I_1$ — Préchauffé, 2 phases

* **Phase A — Chauffe :** $P = 60\,\mathrm{W}$ jusqu'à $T \ge T_{\mathrm{cible}} - 5 = 35\,^\circ\mathrm{C}$, soit $x \le 5\,^\circ\mathrm{C}$.
* **Phase B — Maintien nominal (simulation V2.2) :**
  * $T_{\mathrm{hold}} = 35\,^\circ\mathrm{C}$
  * $P_{\mathrm{hold}} = \dfrac{k_{\mathrm{th}}(T_{\mathrm{hold}} - T_a)}{a}$
  * $P_{\mathrm{hold}} = 7{,}5\,\mathrm{W}$ à $T_a = 20\,^\circ\mathrm{C}$

Puissance constante en simulation. Température finale enregistrée. Conformité du maintien : $\vert{}T_{\mathrm{fin}} - T_{\mathrm{hold}}\vert{} \le 2\,^\circ\mathrm{C}$. Si non conforme, trajectoire signalée « maintien non conforme », conservée séparément.

* **Admissibilité :** $z_0 > 200$
* **Plafond total :** $60\,\mathrm{s}$. Si seuil non atteint, trajectoire non admissible, archivée.
* Aucun ajustement rétrospectif du seuil.

### Vérification numérique de faisabilité

Pour $T_a = 20\,^\circ\mathrm{C}$, $T_{\mathrm{cible}} = 40\,^\circ\mathrm{C}$, $a = 0{,}02$, $k_{\mathrm{th}} = 0{,}01$, $\Delta t_{\mathrm{cond}} = 0{,}1\,\mathrm{s}$ :

| Grandeur | Valeur |
| :--- | :--- |
| Nombre de pas de chauffe | $134$ |
| Durée de chauffe | $13{,}4\,\mathrm{s}$ |
| Température atteinte | $35{,}056\,^\circ\mathrm{C}$ |
| Erreur thermique | $4{,}944\,^\circ\mathrm{C}$ |
| Mémoire $z_A$ | $165{,}6\,^\circ\mathrm{C}\cdot\mathrm{s}$ |
| Nombre de pas de maintien | $70$ |
| Durée de maintien | $7{,}0\,\mathrm{s}$ |
| Température finale | $35{,}052\,^\circ\mathrm{C}$ |
| Mémoire finale | $200{,}2\,^\circ\mathrm{C}\cdot\mathrm{s}$ |
| Durée totale | $20{,}4\,\mathrm{s}$ |

Ces valeurs sont un contrôle de faisabilité numérique nominal, pas une validation physique.

### Maintien physique futur — hors V2.2

$$P_{\mathrm{hold},t} = \mathrm{clip}\!\left(P_{\mathrm{hold,nominal}} + K_{p,\mathrm{hold}}(T_{\mathrm{hold}} - T_t),\, 0,\, P_{\max}\right), \qquad K_{p,\mathrm{hold}} = 1{,}0\,\mathrm{W}/^\circ\mathrm{C}\text{ (fixé)}$$

Ne pas introduire dans les simulations nominales V2.2.

---

## 5. Contrôleurs — gains fixés avant exécution

Aucun ajustement après observation des résultats.

* **P :**
  $$P_{\mathrm{consigne}} = K_p x_t, \qquad K_p = 2{,}0\,\mathrm{W}/^\circ\mathrm{C}$$

* **PI :**
  $$P_{\mathrm{consigne}} = K_p x_t + K_i z_t, \qquad K_i = 0{,}05\,\mathrm{W}/(^\circ\mathrm{C}\cdot\mathrm{s})$$

* **PID :**
  $$P_{\mathrm{consigne}} = K_p x_t + K_i z_t + K_d(x_t - x_{t-1}), \qquad K_d = 0{,}5\,\mathrm{W}\cdot\mathrm{s}/^\circ\mathrm{C}$$
  Avec $x_{-1} = x_0$, d'où un premier terme dérivé nul.

* **TTD :**
  $$P_{\mathrm{consigne}} = K_p x_t + K_i z_t + K_T \cdot \kappa_{\mathrm{code}} \cdot x_t \cdot z_{\mathrm{norm}}, \qquad K_T = 0{,}5\,\mathrm{W}/^\circ\mathrm{C}$$
  Fixé avant exécution, ni optimisé ni réestimé.

$K_T$ est une hypothèse structurelle testée dans ce modèle particulier. Son éventuelle efficacité ne démontre pas l'universalité de la TTD.

Saturation commune après chaque consigne, voir [Section 3](#3-commande-et-saturation-physique).

---

## 6. Identification de $\mathcal{F}_2$ — sans fuite d'information

### Modèle TTD

$$\widehat{x}_{t+1} = c_0 + c_1 x_t + c_2 P_t + c_3 \kappa_{\mathrm{code}} + c_4 P_t z_{\mathrm{norm}}, \qquad P_t = P_{\mathrm{appliqu\acute{e}e},t}$$

$c_0$ est estimé librement, mais $T_a$ du jour est consignée.
Diagnostic : comparer $\hat{c}_0$ à la valeur théorique attendue. Si l'écart dépasse $20\%$, signaler un biais de spécification sans corriger $c_0$ après coup.

### Modèle flexible — sur-ensemble

$$v_t = \left[x_t,\, z_t,\, \kappa_{\mathrm{code}},\, P_t,\, x_t - x_{t-1},\, P_t z_{\mathrm{norm}}\right] \cup \left[x_t^2,\, z_t^2,\, x_t z_t\right]$$

Régression Ridge avec $\lambda_{\mathrm{ridge}} = 1{,}0$ fixé.
Normalisation calculée exclusivement sur les données d'entraînement. Le flexible dispose au minimum des mêmes informations que la TTD, plus des termes supplémentaires. La comparaison est donc structure contrainte vs classe fonctionnelle plus large.

### Innovation

L'innovation aléatoire qui produit $x_{t+1}$ est exclue des entrées principales. Aucune valeur future inconnue au moment de la prédiction ne peut être utilisée.

Pour une future expérience physique, une perturbation externe mesurée et disponible au moment de la prédiction pourra être représentée par $d_t$, distincte de l'innovation non observable.

### Diagnostic oracle — séparé, non comparatif

Publié dans un tableau distinct : « Diagnostic oracle — non comparatif ». Ne participe ni au classement, ni à la performance comparative, ni à une affirmation de supériorité TTD. Sert uniquement à illustrer l'effet de la connaissance de l'innovation.

---

## 7. Jeux de données — séparation stricte

### `D_ident`

* **A. Factoriel :** $2^3 \times 30 = 240$ trajectoires.
  Facteurs : $C$ (limite), $O$ (consigne), $I$ (conditionnement).
  $O_0 = 20\,\mathrm{W}$, $O_1 = 80\,\mathrm{W}$, imposés pendant $20$ pas pour le calcul de $Y$, puis boucle ouverte avec consigne fixe. Puissance toujours saturée.
  Répartition : $80$ par jour, $10$ répétitions par cellule et par jour.

* **B. PRBS :** $40$ trajectoires supplémentaires, non incluses dans les $240$.
  Séquence binaire LFSR 5 bits, polynôme $x^5 + x^2 + 1$, graine `20261207`, premier bit `1`. Niveau `0` $\to 0\,\mathrm{W}$, niveau `1` $\to 100\,\mathrm{W}$, tenu $10$ pas chacun, $200$ pas au total. Transition instantanée à la frontière de bloc, sans rampe.
  Servent à identifier $\mathcal{F}_2$. Ne servent pas au calcul de $\mathcal{T}_3$. Ne servent pas à apprendre une loi de commande.

### `D_reg`

Généré après identification, coefficients gelés.
$30$ trajectoires par modèle : `P`, `PI`, `PID`, `TTD`, `flexible`.
Conditions initiales et perturbations appariées entre modèles.
Graine `20261208`.
Aucune trajectoire de `D_reg` ne sert à réestimer les modèles. Aucune trajectoire de régulation n'est réinjectée dans `D_ident`.

### Traçabilité

Fichiers distincts, graines distinctes, manifestes distincts, empreintes SHA-256 distinctes.

---

## 8. Test factoriel d'ordre trois

Réponse :

$$Y = x_{t+20} - x_t \quad (\text{en } ^\circ\mathrm{C},\text{ sur les } 20 \text{ premiers pas})$$

Contraste :

$$\widehat{\mathcal{T}}_3 = Y_{111} - Y_{110} - Y_{101} - Y_{011} + Y_{100} + Y_{010} + Y_{001} - Y_{000}$$

* **Modèle complet ($M_1$) :** effets principaux + interactions d'ordre 2 + interaction d'ordre 3 + effet jour.
* **Modèle réduit ($M_0$) :** même chose sans interaction d'ordre 3.

### Test de Freedman-Lane, procédure primaire

1. Ajuster $M_0$
2. Extraire les résidus
3. Permuter les résidus à l'intérieur des blocs journaliers
4. Construire $Y^{(b)} = \widehat{Y}_{M_0} + e^{(b)}$
5. Ajuster $M_1$ et calculer $\mathcal{T}_3^{(b)}$
6. Comparer $\vert{}\mathcal{T}_3^{(b)}\vert{}$ à $\vert{}\mathcal{T}_3^{\mathrm{obs}}\vert{}$

$$B = 5000, \qquad p = \frac{1 + \#\{\vert{}\mathcal{T}_3^{(b)}\vert{} \ge \vert{}\mathcal{T}_3^{\mathrm{obs}}\vert{}\}}{5001}, \qquad \alpha = 0{,}01$$

La validité dépend des hypothèses de structure des résidus et d'échangeabilité conditionnelle au sein des blocs. Les diagnostics de résidus et limites d'hétérogénéité doivent être publiés. Le test de Levene est rapporté comme diagnostic, pas comme preuve d'échangeabilité. Si Levene $p < 0{,}01$ ou ratio de variances $> 3$, signaler « hétérogénéité importante, interprétation prudente ».

---

## 9. Sélection et admissibilité

Pour chaque cellule, $50$ candidates générées initialement, par jour et par cellule. Sélection dans l'ordre de génération, critères évalués avant calcul de $Y$ et avant observation des résultats.

Critères :

* $I_0$ : $\vert{}z_0\vert{} < 50$
* $I_1$ : $z_0 > 200$
* Erreur de calibration $< 0{,}5\,^\circ\mathrm{C}$
* Dérive ambiante $< 2\,^\circ\mathrm{C}$

Les $30$ premières admissibles sont retenues : $10$ par cellule par jour. Les candidates restantes sont archivées avec $z_0$ et le motif d'exclusion. Si moins de $30$ admissibles parmi $50$, une nouvelle série de $20$ candidates est générée avec une graine supplémentaire dérivée de manière déterministe et consignée.

Aucune trajectoire n'est sélectionnée en fonction de $Y$, de la performance ou d'un avantage pour un modèle.

* **Calibration :** mesurée avant chaque jour sur thermomètre de référence à $30\,^\circ\mathrm{C}$ et $40\,^\circ\mathrm{C}$. Erreur $= \text{moyenne de } \vert{}T_{\mathrm{capteur}} - T_{\mathrm{ref}}\vert{}$ sur les deux points. Si $> 0{,}5\,^\circ\mathrm{C}$, journée non démarrée.
* **Dérive ambiante :** $\max_t T_{a,t} - \min_t T_{a,t}$ pendant la trajectoire. Si $> 2\,^\circ\mathrm{C}$, trajectoire exclue, motif « dérive $T_a$ ».
* **Température hors intervalle :** intervalle autorisé $[15, 60]\,^\circ\mathrm{C}$.
  * En `D_ident` : trajectoire arrêtée, exclue, motif consigné.
  * En `D_reg` : comptée comme échec de régulation, $L_{\mathrm{reg}} = +\infty$ pour cette trajectoire.

---

## 10. Validation prédictive

Séparation au niveau trajectoire : jamais d'observations d'une même trajectoire réparties entre train et test.

* $K = 5$
* `seed_split = 20261206`
* Mêmes plis pour tous les modèles

Métrique principale :

$$J_{\mathrm{CV}} = \mathrm{MSE} \text{ sur prédictions hors échantillon}$$

Métriques secondaires : MAE, biais moyen, MSE par cellule, MSE par jour, stabilité des coefficients. Hyperparamètres fixés avant exécution. Aucune optimisation rétrospective.

---

## 11. Évaluation de la régulation

$30$ trajectoires par contrôleur, conditions initiales et perturbations appariées.

$$L_{\mathrm{reg}}(M) = \frac{1}{T}\sum_{t=1}^{T} x_t^2 + 0{,}001 \cdot \frac{1}{T}\sum_{t=1}^{T} P_{\mathrm{appliqu\acute{e}e},t}^2$$

Résultats : perte, erreur quadratique thermique, effort énergétique, puissance moyenne, nombre de saturations, durée à saturation, dépassements thermiques, trajectoires non conformes.

Distinction verrouillée :

* **Saturation de commande :** $P_{\mathrm{consigne}} \ne P_{\mathrm{appliqu\acute{e}e}}$ par `clip` — normal
* **Dépassement de consigne :** $P_{\mathrm{consigne}} > P_{\max}$ — normal
* **Violation physique :** $P_{\mathrm{appliqu\acute{e}e}} > P_{\max} + 0{,}01\,\mathrm{W}$ — anormal, doit être `0`
* **Dépassement de température :** $T_t$ hors $[15, 60]\,^\circ\mathrm{C}$ — compté séparément

---

## 12. Stabilité locale

Cas linéarisé non saturé, sans perturbation, sans interaction $\beta$ :

$$A = \begin{bmatrix} 0{,}95 & -0{,}001 \\ 1 & 1 \end{bmatrix}, \qquad \lambda^2 - 1{,}95\lambda + 0{,}951 = 0$$

$$\Delta = -0{,}0015, \qquad \vert{}\lambda\vert{} = \sqrt{0{,}951} \approx 0{,}9752 < 1$$

Stabilité asymptotique locale du système linéarisé considéré. Ne constitue pas une preuve de stabilité globale en présence de saturation, perturbations ou interaction du générateur B.

---

## 13. Paramètres et graines gelés

| Paramètre | Valeur |
| :--- | :--- |
| Température cible | $40\,^\circ\mathrm{C}$ |
| $a$ | $0{,}02$ |
| $k_{\mathrm{th}}$ | $0{,}01$ |
| $\Delta t_{\mathrm{mesure}}$ | $1\,\mathrm{s}$ |
| $\Delta t_{\mathrm{cond}}$ | $0{,}1\,\mathrm{s}$ |
| Durée de mesure | $200$ pas |
| $P_{\max,K1}$ | $100\,\mathrm{W}$ |
| $P_{\max,K2}$ | $50\,\mathrm{W}$ |
| $O_0$ | $20\,\mathrm{W}$ |
| $O_1$ | $80\,\mathrm{W}$ |
| $P_{\mathrm{pr\acute{e}chauffage}}$ | $60\,\mathrm{W}$ |
| Seuil $I_0$ | $\Vert{}z_0\Vert{} < 50$ |
| Seuil $I_1$ | $z_0 > 200$ |
| Durée max $I_1$ | $60\,\mathrm{s}$ |
| $K_p$ | $2{,}0$ |
| $K_i$ | $0{,}05$ |
| $K_d$ | $0{,}5$ |
| $K_T$ | $0{,}5\,\mathrm{W}/^\circ\mathrm{C}$ |
| $\lambda_{\mathrm{ridge}}$ | $1{,}0$ |
| $\beta$ | $0{,}0005$ |
| Permutations | $5000$ |
| Seuil statistique | $0{,}01$ |
| Plis CV | $5$ |

| Usage | Graine |
| :--- | :--- |
| Randomisation factorielle | `20261204` |
| Perturbations | `20261205` |
| Séparation des plis | `20261206` |
| PRBS | `20261207` |
| Régulation | `20261208` |

Les graines ne doivent pas être réutilisées pour des usages différents.

---

## 14. Installation et exécution

```bash
# 1. Cloner
git clone [https://github.com/TON_PSEUDO/ttd-v22.git](https://github.com/TON_PSEUDO/ttd-v22.git)
cd ttd-v22

# 2. Tests de faisabilité — doivent tous passer avant toute exécution
python -m pytest tests/test_feasibility.py -v

# 3. Exécution v0.2
python main.py
