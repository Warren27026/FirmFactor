# FirmFactor — Catalogue des KPI

Version du 30 novembre 2026

FirmFactor retient 26 indicateurs : 15 sont calculables dès maintenant à partir des avis collectés, 11 nécessitent d'abord l'annotation manuelle et l'entraînement des modèles d'analyse du texte. Six mesures complémentaires valident ces modèles.

## Utilisateurs et objectifs

Les indicateurs servent deux publics et quatre questions.

| Public | Question | Indicateurs |
| --- | --- | --- |
| Client (application, site) | « Puis-je faire confiance à cette entreprise ? » | C1 à C5 |
| Manager — objectif 1 : santé de la réputation et position concurrentielle | « Où en est notre réputation face aux concurrents ? » | R1 à R8 |
| Manager — objectif 2 : problèmes majeurs et causes | « Qu'est-ce qui fait fuir nos clients, et par quoi commencer ? » | P1 à P7 |
| Manager — objectif 3 : dérives, alertes et suivi des actions | « Quelque chose se dégrade-t-il, et nos actions marchent-elles ? » | D1 à D6 |

## Deux familles d'indicateurs

| Famille | Ce qu'elle utilise | Indicateurs |
| --- | --- | --- |
| **A — Calculables dès maintenant** | Les données collectées : note en étoiles, dates, avis vérifié, réponse de l'entreprise et son délai, TrustScore. Vues `avis_analyse` et `avis_hebdo` | C1, C2, C3, C4 · R1, R2 (version étoiles), R3, R4, R5, R6 · D1, D2, D4, D5, D6 |
| **B — Après annotation, NLP et entraînement** | Ce que les modèles tirent du texte : sentiment, aspects évoqués et leur sentiment, ton des réponses. Table `predictions` | C5 · R2 (version texte), R7, R8 · P1 à P7 · D3 |

R2 apparaît dans les deux familles : il se calcule d'abord avec les étoiles, puis avec le sentiment du texte quand le modèle est prêt.

## Règles communes et fenêtres de temps

Un indicateur n'est affiché qu'avec sa période, son nombre d'avis, et seulement s'il est fiable.

### Six règles valables pour tous les indicateurs

1. **Période et volume visibles :** chaque chiffre affiche la période couverte et le nombre d'avis (n) qui le fondent.
2. **Seuils de fiabilité :** n ≥ 30 pour un indicateur sur 90 jours ou sur un mois ; n ≥ 20 pour une semaine. En dessous, l'indicateur affiche « non significatif » au lieu d'une valeur.
3. **Couverture :** seuls les avis `dans_couverture` sont utilisés. Pour 7 entreprises (Cdiscount, Back Market, lastminute.com, Voyage Privé, Opodo, DPD, Colis Privé), la collecte n'est complète qu'à partir de `debut_couverture` ; une fenêtre qui commence avant cette date est marquée « non fiable ».
4. **Filtres :** note, avis vérifiés, réponses et délais sont calculés sur `a_garder` (81 133 avis, doublons exclus) ; tout ce qui vient du texte (sentiment, aspects, ton) sur `a_garder_nlp` (81 014 avis en français). La part d'avis écartés est affichée.
5. **Temps :** toutes les dates en heure de Paris ; tous les délais en heures.
6. **Comparaison :** une entreprise n'est comparée qu'aux entreprises de son secteur (20 par secteur), jamais d'un secteur à l'autre, car les attentes et les biais diffèrent.

### Cinq fenêtres de temps

| Code | Fenêtre | Sert à | Donnée de base |
| --- | --- | --- | --- |
| G90 | Les 90 derniers jours, recalculés chaque semaine | Décrire l'état actuel et classer les entreprises | `avis_analyse` |
| M | Le mois calendaire | Suivre l'évolution mois par mois | `indicateurs_mensuels` |
| T30 / T90 | Les 30 derniers jours contre les 30 précédents ; les 90 derniers contre les 90 précédents | Mesurer une tendance | `avis_analyse` |
| S8 | Une semaine comparée aux 8 semaines qui la précèdent | Déclencher des alertes | `avis_hebdo` |
| E | La période d'un événement ou d'une action contre les 4 semaines d'avant | Mesurer l'effet d'un événement (Black Friday) ou d'une action | `avis_analyse` |

L'historique couvre 6 mois (9 mai – 9 novembre 2026). T90 n'est calculable que si les deux périodes de 90 jours sont couvertes ; chaque semaine de collecte supplémentaire allonge l'historique et rend les alertes plus sûres.

---

# Partie A — KPI calculables dès maintenant

Ces 15 indicateurs reposent uniquement sur les données collectées et peuvent alimenter le tableau de bord dès aujourd'hui.

## A.1 Vue client

Objectif : permettre au client de juger en quelques secondes si une entreprise est fiable, sans se laisser tromper par une note gonflée ou un petit nombre d'avis.

| KPI | Ce qu'il mesure | Calcul | Données et fenêtre | Comment le lire |
| --- | --- | --- | --- | --- |
| **C1 — Note lissée** | La note de l'entreprise, corrigée pour qu'un petit nombre d'avis ne la fausse pas | (n × note moyenne de l'entreprise + 30 × note moyenne du secteur) / (n + 30), n = nombre d'avis de la période. Moyenne bayésienne : avec peu d'avis, la note est tirée vers la moyenne du secteur | `avis_analyse.note`, `secteur` ; filtres `a_garder`, `dans_couverture` · G90 | De 1 à 5. Une entreprise avec 22 avis à 4,5 ne passe plus devant une entreprise avec 2 000 avis à 4,3 |
| **C2 — Tendance** | Le sens de l'évolution récente de la note | Note des 30 derniers jours − note des 30 jours précédents ; même calcul sur 90 jours si les deux périodes sont couvertes | `avis_analyse.note`, `jour` · T30, T90 ; au moins 30 avis par période | Affichée en flèche : hausse si l'écart dépasse +0,2 point, baisse s'il est inférieur à −0,2, stable entre les deux (seuils proposés). Une baisse sur une bonne note signale une dégradation en cours |
| **C3 — Indice de confiance** | À quel point la note repose sur des avis spontanés plutôt que sollicités par l'entreprise | Deux valeurs côte à côte : part d'avis vérifiés (avis `verifie` / total) et note moyenne des avis non vérifiés (« note spontanée ») | `avis_analyse.verifie`, `note` · G90 ; au moins 30 avis non vérifiés | Part de vérifiés et note sont corrélées à 0,63 ; les entreprises qui invitent massivement ont 3,85 de moyenne contre 2,19. Note haute et note spontanée basse = prudence |
| **C4 — Position dans le secteur** | Le classement de l'entreprise face à ses 19 concurrents | Rang de C1 parmi les 20 entreprises du secteur, sur la même période ; aussi en percentile | C1 de tout le secteur · G90 ; entreprises « non fiables » signalées | « 3e sur 20 en livraison de colis ». Classement honnête : note lissée et même période pour tous |

## A.2 Réputation et position concurrentielle

Objectif 1 : donner au manager un état fiable de sa réputation, la comparer à celle de ses concurrents et repérer ce qui la fausse ou la menace.

| KPI | Ce qu'il mesure | Calcul | Données et fenêtre | Comment le lire |
| --- | --- | --- | --- | --- |
| **R1 — Note lissée et rang** | L'état de la réputation et la place dans le secteur | Identique à C1 (note lissée) et C4 (rang), vus par le manager | Comme C1 et C4 · G90 pour l'état actuel, M pour l'historique | Le point de départ de toute lecture : « notre note est de 3,8, nous sommes 7e sur 20 » |
| **R2 — Sentiment net (version étoiles)** | Le rapport de force entre clients satisfaits et mécontents | % d'avis à 4 ou 5 étoiles − % d'avis à 1 ou 2 étoiles ; de −100 à +100 | `avis_analyse.note` · G90, M | Plus parlant qu'une moyenne, car les notes sont très polarisées (34 % à 1 étoile, 41 % à 5 étoiles). Négatif = les mécontents dominent. Même principe que le NPS. Remplacé par la version texte en partie B |
| **R3 — Écart d'invitation** | À quel point la note est gonflée par les avis que l'entreprise sollicite | Note moyenne des avis vérifiés − note moyenne des avis non vérifiés | `avis_analyse.verifie`, `note` · G90, M ; au moins 30 avis dans chaque groupe | Proche de 0 = note cohérente ; +1,5 point ou plus = la note repose surtout sur des clients sollicités. Pour le manager : ses clients spontanés sont moins satisfaits que la note officielle ne le dit |
| **R4 — Réactivité aux mécontents** | La capacité à répondre aux clients insatisfaits, et la rapidité | Taux de réponse aux avis à 1 ou 2 étoiles (avis négatifs avec réponse / avis négatifs) ; délai médian de réponse en heures | `avis_analyse.a_reponse`, `delai_reponse_heures`, `note` · G90, M | Répondre aux avis 5 étoiles n'améliore pas la réputation, répondre vite aux mécontents si. Délai médian observé : environ 19 h. Certaines entreprises ne répondent jamais (0 %) |
| **R5 — Personnalisation des réponses** | La part des réponses écrites pour le client, et non copiées-collées | Réponses normalisées (minuscules, sans ponctuation ni balises) ; une réponse identique ou quasi identique à une autre réponse de la même entreprise est « générique ». R5 = % de réponses non génériques | `avis_analyse.reponse_propre` · G90, M ; au moins 30 réponses ; sans objet si aucune réponse | Taux de réponse élevé et faible personnalisation = réponses automatiques, perçues comme du mépris. Premier niveau de R8 |
| **R6 — Tendance de réputation** | Une dégradation (ou amélioration) récente, invisible dans la note officielle | Note moyenne des 30 derniers jours − TrustScore affiché par Trustpilot | `avis_analyse.note`, `entreprises.note_trustpilot` (relevé début novembre 2026) · T30 | Le TrustScore porte sur toute l'histoire de l'entreprise. Nettement négatif = expérience récente pire que la réputation affichée. Exemple : Cdiscount affiche 4,1, mais 3,6 sur nos 6 mois |

## A.3 Dérives, alertes et suivi des actions

Objectif 3 : prévenir le manager dès qu'une situation se dégrade anormalement, et mesurer si un événement ou une action a changé la perception des clients.

Les alertes utilisent le **z-score** : (valeur de la semaine − moyenne des 8 semaines précédentes) / écart-type de ces 8 semaines. Il compare l'entreprise à son propre fonctionnement habituel, pas aux autres.

**Règle d'alerte commune :** niveau orange (vigilance) si z > 2, niveau rouge (alerte) si z > 3. Uniquement sur une semaine `semaine_complete` et `fiable` comptant au moins 20 avis, et seulement si les 8 semaines de référence sont disponibles. Sans ces conditions, les petites entreprises déclenchent de fausses alertes.

| KPI | Ce qu'il mesure | Calcul | Données et fenêtre | Comment le lire |
| --- | --- | --- | --- | --- |
| **D1 — Alerte d'insatisfaction** | Une hausse anormale de la part de clients mécontents | z-score de la part d'avis à 1 ou 2 étoiles de la semaine | `avis_hebdo.part_negatifs`, `nb_avis`, `semaine_complete`, `fiable` · S8 | Exemple : « 58 % d'avis négatifs cette semaine contre 30 % d'habitude : alerte rouge ». Une entreprise toujours critiquée ne déclenche rien ; seul un changement brutal déclenche |
| **D2 — Pic de volume** | Un afflux soudain d'avis | z-score du nombre d'avis de la semaine | `avis_hebdo.nb_avis` · S8 | Pic et alerte D1 = incident probable (panne, grève, colis perdus). Pic sans hausse des négatifs = forte activité commerciale (soldes, Black Friday) |
| **D4 — Effet d'un événement** | L'impact d'un événement extérieur sur la perception des clients | Pour R2, la part de négatifs, le volume et R4 : valeur pendant l'événement − moyenne des 4 semaines précédentes, avec le nombre d'avis de chaque période | `avis_analyse`, filtré sur les deux périodes · E | Cas d'étude : Black Friday (27 novembre 2026) et les semaines de livraison qui suivent, contre les 4 semaines d'avant. Nécessite la collecte hebdomadaire. La livraison de colis devrait être le secteur le plus touché |
| **D5 — Effet d'une action** | Si une action décidée par le manager a amélioré la perception des clients | Même calcul que D4 autour d'une date d'action saisie par le manager : 4 semaines après contre 4 semaines avant | `avis_analyse` ; date et description de l'action saisies dans le tableau de bord · E | Exemple : « depuis le renfort du service client, la part de négatifs est passée de 42 % à 31 % ». Indicateur de suivi, pas preuve de cause : d'autres facteurs peuvent jouer |
| **D6 — Retour à la normale** | La capacité de réaction après une crise | Nombre de semaines entre une alerte D1 et la première semaine où le z-score repasse sous 2 | Série des z-scores D1 · S8, semaine après semaine | « Crise résorbée en 2 semaines » contre « toujours en alerte après 5 semaines ». Comparé au secteur, il distingue les entreprises qui réagissent de celles qui subissent |

---

# Partie B — KPI après annotation, NLP et entraînement

Ces 11 indicateurs exploitent ce que disent les textes ; ils ne peuvent être calculés qu'une fois les modèles entraînés et validés.

## B.0 Prérequis

Les indicateurs de cette partie dépendent d'une chaîne d'étapes, dans cet ordre :

1. **Annotation manuelle** de 500 avis : sentiment global, aspects évoqués et sentiment de chaque aspect, selon le guide d'annotation (50 avis communs pour mesurer l'accord entre annotateurs).
2. **Entraînement** d'un modèle de sentiment et d'un modèle d'aspects sur ces annotations.
3. **Validation** des modèles sur un jeu de test annoté à la main (mesures M1 à M6).
4. **Prédiction** sur les 81 014 avis `a_garder_nlp`, écrite dans la table `predictions`.
5. **Calcul** des indicateurs ci-dessous.

Les 12 aspects suivis sont : livraison, remboursement, service client, produit, prix, site et application, annulation, fraude, transport, hébergement, personnel, autre. Un aspect n'est compté que s'il est explicitement évoqué dans l'avis.

## B.1 Vue client

Objectif : dire concrètement au client sur quoi l'entreprise est bonne ou mauvaise.

| KPI | Ce qu'il mesure | Calcul | Données et fenêtre | Comment le lire |
| --- | --- | --- | --- | --- |
| **C5 — Points forts et points faibles** | Les aspects les mieux et les moins bien perçus par les clients | Les 2 aspects au meilleur sentiment net (P2) et les 2 au pire, parmi ceux cités au moins 30 fois | `predictions.aspects` · G90 | « Points forts : prix, site. Points faibles : service client, remboursement ». Un aspect cité moins de 30 fois n'apparaît pas |

## B.2 Réputation et position concurrentielle

Objectif 1 : mesurer la satisfaction exprimée dans les mots, et la résumer en un chiffre fiable pour le manager.

| KPI | Ce qu'il mesure | Calcul | Données et fenêtre | Comment le lire |
| --- | --- | --- | --- | --- |
| **R2 — Sentiment net (version texte)** | Le rapport de force entre avis positifs et négatifs selon leur contenu | % d'avis au sentiment positif − % au sentiment négatif, d'après le modèle ; de −100 à +100 | `predictions.sentiment`, filtre `a_garder_nlp` · G90, M | Remplace la version étoiles. Un avis 5 étoiles au texte négatif existe : le texte reflète mieux l'expérience vécue. L'écart entre les deux versions est lui-même instructif |
| **R7 — Score de réputation 0–100** | Une synthèse de la satisfaction réelle et de la réactivité, en un chiffre | Combinaison pondérée, ramenée sur 100, de la note spontanée lissée (avis non vérifiés), du sentiment net texte (R2) et de la réactivité aux mécontents (R4). Poids justifiés ; analyse de sensibilité pour vérifier que le classement reste stable | C3, R2, R4 · G90, M | Résumé à lire avec ses trois composantes, jamais seul. N'utilise pas deux fois la même information et ne pénalise pas deux fois une entreprise qui ne répond pas. R8 n'y entre qu'une fois validé |

## B.3 Problèmes majeurs et causes

Objectif 2 : identifier ce qui fait fuir les clients, mesurer ce que chaque problème coûte et en donner les causes, pour que le manager sache par où commencer. Tous ces indicateurs se calculent par aspect, pour une entreprise ou pour un secteur.

| KPI | Ce qu'il mesure | Calcul | Données et fenêtre | Comment le lire |
| --- | --- | --- | --- | --- |
| **P1 — Taux de mention** | Ce qui occupe l'esprit des clients | Avis qui évoquent l'aspect / total des avis, en % | `predictions.aspects` · G90, M | « La livraison est évoquée dans 4 avis sur 10 ». Fréquent ne veut pas dire grave : à lire avec P2 et P3 |
| **P2 — Performance par aspect** | Si l'aspect est bien ou mal vécu | Sentiment net sur l'aspect : % de mentions positives − % de mentions négatives, parmi les avis qui l'évoquent ; de −100 à +100 | Sentiment par aspect dans `predictions.aspects` · G90, M ; au moins 30 mentions | Une valeur proche de −100 signifie que presque toutes les mentions de l'aspect sont négatives |
| **P3 — Impact sur la note** | Combien de points de note coûte un problème sur l'aspect : son « importance » | Note moyenne des avis négatifs sur l'aspect − note moyenne des autres avis ; confirmé par une régression de la note sur les aspects négatifs, qui isole l'effet de chacun | `predictions.aspects`, `avis_analyse.note` · G90 | Une phrase du type « un problème de remboursement coûte en moyenne 2 points de note » : le chiffre le plus parlant pour un manager |
| **P4 — Indice de priorité** | Le classement unique des chantiers à traiter en premier | Part d'avis négatifs sur l'aspect × valeur absolue de l'impact (P3) | P1, P2, P3 · G90, M | Un aspect fréquent mais peu grave, ou grave mais rare, descend. Le haut de la liste = ce qui fait perdre le plus de points au total |
| **P5 — Matrice IPA** | Les aspects à la fois importants pour les clients et mal réalisés | Chaque aspect est un point placé selon son importance (P3, en ordonnée) et sa performance (P2, en abscisse) ; les cases sont séparées par les médianes du secteur | P2, P3 · G90 | Voir la matrice ci-dessous : la case « priorité absolue » = les problèmes majeurs |
| **P6 — Écart au secteur** | Si un problème est propre à l'entreprise ou commun à tout le secteur | Performance de l'entreprise sur l'aspect (P2) − performance médiane du secteur sur le même aspect | P2 de tout le secteur · G90 | Très négatif = problème propre à l'entreprise, levier d'action prioritaire. Mauvais partout (retards chez tous les transporteurs) = problème du secteur |
| **P7 — Causes** | Pourquoi un problème existe, avec les mots des clients | Pour les aspects en tête de P4 : expressions de 2 à 3 mots les plus fréquentes et spécifiques dans leurs avis négatifs, et 2 ou 3 extraits d'avis anonymisés | `avis_traites.texte_complet` des avis négatifs sur l'aspect · G90 | « Livraison : "jamais reçu", "point relais sans accord", "livreur n'a pas sonné" ». Le chiffre dit où est le problème, les extraits disent pourquoi |

### Matrice IPA (P5)

|  | Performance faible | Performance forte |
| --- | --- | --- |
| **Importance forte** | **Priorité absolue** : problèmes majeurs à traiter en premier | **Points forts à maintenir** : importants et bien réalisés |
| **Importance faible** | **Faible priorité** : mal réalisés, mais peu d'impact sur la note | **Effort superflu** : bien réalisés, peu d'impact sur la note |

Chaque aspect devient un point de la matrice, pour une entreprise ou un secteur, sur 90 jours. Les aspects de la case « priorité absolue » forment la liste des problèmes majeurs, classés par l'indice de priorité (P4).

## B.4 Dérives par aspect

Objectif 3 : dire au manager précisément quel sujet dérape, pas seulement que « ça va mal ».

| KPI | Ce qu'il mesure | Calcul | Données et fenêtre | Comment le lire |
| --- | --- | --- | --- | --- |
| **D3 — Alerte par aspect** | Une hausse anormale des mentions négatives d'un aspect | Pour chaque aspect : z-score de la part de mentions négatives de la semaine par rapport aux 8 semaines précédentes. Même règle que D1 (orange si z > 2, rouge si z > 3), au moins 20 mentions dans la semaine | `predictions.aspects` agrégé par semaine · S8 | « Alerte rouge sur la livraison cette semaine ». Avec D1, il explique une alerte globale ; avec D4, il montre quels aspects le Black Friday a dégradés |

## B.5 Qualité et ton des réponses

Objectif 1 : juger la manière dont l'entreprise répond à ses clients, au-delà du simple fait de répondre (R4) ou de personnaliser (R5).

| KPI | Ce qu'il mesure | Calcul | Données et fenêtre | Comment le lire |
| --- | --- | --- | --- | --- |
| **R8 — Qualité et ton des réponses** | Si les réponses écoutent, s'excusent, proposent une solution, ou au contraire se défendent | Chaque réponse est évaluée sur les 5 critères ci-dessous. Score = part des réponses qui remplissent les critères positifs − part des réponses défensives ; calculé séparément sur les réponses aux avis négatifs | `reponse_propre` (29 754 réponses anonymisées), critères prédits dans `predictions` · G90, M ; au moins 30 réponses ; « sans objet » si l'entreprise ne répond jamais | Suit si une entreprise améliore sa façon de répondre après une crise (lien avec D5). Une entreprise qui ne répond pas n'est pas pénalisée ici : c'est déjà mesuré par R4 |

| Critère | Question posée | Exemple |
| --- | --- | --- |
| Empathie | La réponse reconnaît-elle le problème ou le ressenti du client ? | « Nous comprenons votre frustration » |
| Excuses | L'entreprise s'excuse-t-elle quand elle est en tort ? | « Nous sommes désolés pour ce retard » |
| Solution concrète | Propose-t-elle une action précise ? | Remboursement, renvoi, geste commercial |
| Personnalisation | Répond-elle au problème réel plutôt que par une formule générique ? | Lien avec R5 |
| Ton défensif | Rejette-t-elle la faute sur le client ou un tiers ? | « Le transporteur est responsable » |

**Construction d'ici la soutenance finale (25 février 2027) :**

1. Premier niveau sans modèle : copier-coller (R5) et mots-clés d'excuses et de solutions.
2. Annotation d'environ 200 réponses sur les 5 critères, avec un échantillon commun et une mesure d'accord (kappa).
3. Un classifieur par critère (TF-IDF + régression logistique, puis CamemBERT si le temps le permet), évalué sur des réponses annotées.
4. R8 par entreprise, comparé au secteur et suivi chaque mois.

## B.6 Mesures de validation des modèles

Objectif : prouver que les indicateurs de la partie B reposent sur des modèles fiables. Ces mesures figurent dans le rapport technique, pas dans le tableau de bord. Le jeu `validation` sert à régler les modèles, jamais à les noter.

| # | Mesure | Ce qu'elle représente | Comment on l'obtient | Données |
| --- | --- | --- | --- | --- |
| M1 | F1-macro et F1 par classe | La qualité du modèle de sentiment, classe par classe | Moyenne des F1 des classes positif, négatif et neutre ; le neutre (5 à 6 % des avis) est suivi à part car instable | Principal : environ 200 avis de `jeu = 'test'` annotés à la main. Secondaire : les 7 978 avis de test, sentiment déduit des étoiles |
| M2 | Matrice de confusion | Les erreurs du modèle, par paire de classes | Tableau prédiction × réalité | Mêmes données que M1 |
| M3 | Kappa entre annotateurs | La fiabilité de la grille d'annotation | Kappa de Fleiss sur le sentiment global et sur la présence de chaque aspect ; > 0,6 = accord satisfaisant | Les 50 avis communs |
| M4 | Accord annotation / étoiles | Le bruit des étiquettes déduites des étoiles | % d'avis où le sentiment annoté diffère du sentiment déduit des étoiles | Les 500 avis annotés |
| M5 | F1 par aspect | La qualité de la détection de chaque aspect et de son sentiment | F1 de détection (présent / absent) et justesse du sentiment quand l'aspect est détecté | Test annoté à la main |
| M6 | Résultats par secteur | Si le modèle fonctionne aussi bien en commerce, voyages et livraison | M1 et M5 calculés secteur par secteur | Test |

**Pourquoi un test annoté à la main :** dans `jeu = 'test'`, le sentiment est déduit des étoiles. Un F1 élevé y prouve seulement que le modèle devine les étoiles, pas qu'il comprend le texte.

---

# Accueil du tableau de bord manager

Cinq chiffres résument la situation dès l'ouverture ; le détail se consulte page par page.

| Chiffre affiché | Indicateurs | Disponible |
| --- | --- | --- |
| Note lissée et rang dans le secteur | R1 | Maintenant |
| Sentiment net et tendance | R2, R6 | Maintenant (version étoiles), puis version texte |
| Problème n° 1 et son coût en points de note | P4, P3 | Après entraînement |
| Alertes actives cette semaine | D1, puis D3 | Maintenant, puis par aspect |
| Réactivité aux mécontents | R4 | Maintenant |

# Conséquences pour la base de données

- **À ajouter dans `indicateurs_mensuels` :** `note_lissee`, `sentiment_net`, `note_spontanee`, `part_verifies`, `taux_reponse_negatifs`, `part_reponses_personnalisees`, `fiable`, puis `score_ton_reponses` (R8).
- **À modifier :** `delai_reponse_jours` devient `delai_reponse_heures`.
- **Indicateurs G90 et S8 :** calculés par des vues, recalculées automatiquement à chaque collecte.
- **Table `predictions` :** sentiment, aspects avec leur sentiment, puis critères de ton des réponses.
