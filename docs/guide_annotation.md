# Guide d’annotation des avis Trustpilot

## Objectif du lot pilote

Warren, Franck et Joël annotent **les mêmes 30 avis**, chacun dans son fichier CSV. On comparera ensuite leurs réponses pour résoudre les désaccords avant d’annoter le corpus principal. Le lot contient deux avis pour chaque combinaison des trois secteurs et des cinq notes en étoiles. Il sert à calibrer les règles ; sa répartition équilibrée ne représente pas la fréquence réelle des notes dans le corpus.

Les fichiers sont `data/annotation/pilote_2026-11-18/pilote_warren.csv`, `pilote_franck.csv` et `pilote_joel.csv`. Chaque ligne est identifiée par `avis_id`. Les colonnes à remplir sont **`sentiment`**, **`aspects`** et, si nécessaire, **`commentaire`**. Laisser toutes les autres colonnes intactes.

## Ce qu’il faut lire

Lire le **titre et le texte** de l’avis. La note, le nom de l’entreprise et le secteur aident à comprendre le contexte, mais ne déterminent pas les étiquettes. Une note de cinq étoiles peut accompagner un texte négatif ; il faut alors annoter le sens du texte et signaler l’écart dans `commentaire`.

Ne pas utiliser de prédiction automatique pour remplir le lot pilote. Si un avis est impossible à interpréter malgré le titre et le texte, laisser `sentiment` vide et expliquer pourquoi dans `commentaire`. On tranchera ce cas ensemble ; ne pas deviner.

## 1. Sentiment global

Saisir **une seule** des trois valeurs exactes dans `sentiment` :


| Valeur    | Décision                                                                                                                          |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `positif` | L’auteur exprime une satisfaction globale envers l’expérience.                                                                  |
| `negatif` | L’auteur exprime une insatisfaction globale envers l’expérience.                                                                |
| `neutre`  | L’avis est surtout factuel, ambigu, ou présente des éléments positifs et négatifs de poids comparable sans conclusion claire. |

Évaluer l’ensemble du message. Une réserve mineure ne rend pas automatiquement un avis négatif ; un compliment isolé ne rend pas automatiquement positive une plainte générale. Pour l’ironie, retenir le sens voulu par l’auteur et ajouter une explication dans `commentaire`.

## 2. Aspects et sentiment par aspect

Dans `aspects`, écrire chaque sujet **mentionné explicitement** sous la forme `aspect:sentiment`, séparé par `;`. Exemple : `livraison:positif;service_client:negatif`. Les trois sentiments autorisés sont les mêmes que pour le sentiment global. Laisser `aspects` vide si aucun sujet précis n’est identifiable. Ne pas inférer un sujet à partir de la seule note.


| Code à saisir     | Inclure                                                                                   |
| ------------------ | ----------------------------------------------------------------------------------------- |
| `prix`             | Prix, frais, promotions, rapport qualité-prix.                                           |
| `livraison`        | Livraison, acheminement, délai de réception ; pour les voyages, ponctualité du trajet. |
| `qualite`          | Qualité du produit ou de la prestation vécue, état, fiabilité.                        |
| `service_client`   | SAV, support, assistance et résolution des demandes.                                     |
| `accueil`          | Courtoisie et comportement du personnel, livreur ou conducteur.                           |
| `site_application` | Site, application, recherche, réservation, commande ou paiement en ligne.                |
| `remboursement`    | Retour, annulation, remboursement et litige financier.                                    |
| `autre`            | Sujet précis qui ne correspond à aucun code précédent ; le nommer dans`commentaire`.  |

Un aspect peut avoir un sentiment différent du sentiment global. Si l’auteur mentionne un aspect sans l’évaluer, utiliser `neutre` pour cet aspect. Ne pas dupliquer le même code dans une cellule. Si un même aspect reçoit des jugements opposés sans bilan clair, utiliser `aspect:neutre` et préciser le cas dans `commentaire`.

### Exemples fictifs


| Texte                                                                          | `sentiment` | `aspects`                                        |
| ------------------------------------------------------------------------------ | ----------- | ------------------------------------------------ |
| « Livraison rapide et produit impeccable. »                                  | `positif`   | `livraison:positif;qualite:positif`              |
| « Le produit est bon, mais le SAV ne répond jamais. Je ne recommande pas. » | `negatif`   | `qualite:positif;service_client:negatif`         |
| « Commande passée lundi, reçue jeudi. »                                    | `neutre`    | `livraison:neutre`                               |
| « Prix correct, trajet en retard, mais conducteur très aimable. »           | `neutre`    | `prix:positif;livraison:negatif;accueil:positif` |

## 3. Remplir et remettre les fichiers

1. Ouvrir **son propre fichier**. Les trois personnes doivent travailler indépendamment sur les mêmes 30 `avis_id`.
2. Remplir `sentiment` et `aspects` selon les règles ci-dessus. Utiliser `commentaire` pour tout doute, ironie, texte incohérent ou proposition de nouveau sujet.
3. Ne pas modifier `avis_id`, les textes et les autres colonnes source. Si le fichier est trié, trier **toutes les colonnes ensemble**.
4. Enregistrer au format **CSV UTF-8** en conservant le nom du fichier. Éviter de laisser Excel convertir ou tronquer les identifiants.
5. Une fois les trois fichiers terminés, les comparer par `avis_id`. Discuter les désaccords, consigner les décisions dans ce guide et fixer une étiquette de référence pour chaque avis.

Ne pas encore utiliser ce lot comme jeu de test final. Après la calibration, il faudra tirer et annoter séparément un échantillon d’entraînement et un échantillon de test ; les étiquettes du test ne doivent pas servir à ajuster les règles ou le modèle.

Les fichiers contiennent des textes d’avis. Les partager dans l’espace de travail de l’équipe. Le dossier `data/` est exclu de Git.
