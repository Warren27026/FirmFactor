# Collecte quotidienne des avis

Le workflow [collecte-quotidienne.yml](../.github/workflows/collecte-quotidienne.yml) se lance chaque jour à 02 h 17 UTC. Il répartit les entreprises entre deux jobs successifs, chacun limité à 350 minutes. Le lancement manuel est également disponible dans l'onglet Actions.

## Activation

1. Dans GitHub, ouvrir **Settings → Secrets and variables → Actions → New repository secret**.
2. Créer le secret `DATABASE_URL` avec l'URL PostgreSQL **Session pooler** du projet Supabase. Copier la valeur depuis le bouton **Connect** de Supabase ; ne pas publier le fichier `.env` local.
3. Pousser le workflow sur la branche `main`, puis lancer une première exécution avec **Run workflow** et vérifier les journaux des deux jobs.

Le workflow échoue explicitement si le secret ou Chrome manque. Les runners GitHub sont temporaires : aucun profil Chrome local ni fichier de collecte n'est réutilisé. Les avis sont écrits directement dans `public.avis`.

## Reprise et périmètre

La liste vient de [cibles_6mois.csv](../scraping/cibles_6mois.csv). Chaque entreprise reste dans un seul job, même si plusieurs recherches par note sont prévues. Pour chaque entreprise, la collecte repart de `public.entreprises.derniere_collecte`, avec un jour de recouvrement, et ne parcourt les pages triées par récence que jusqu'à cette date. Si la date manque, le premier passage examine jusqu'à six mois d'avis.

Chaque page valide est insérée en base dès son traitement. Les avis déjà présents, identifiés par `(entreprise_id, id_externe)`, sont ignorés. La date de dernière collecte n'avance qu'après la fin de **toutes** les recherches de l'entreprise. Un échec ou une interruption entraîne donc un nouveau balayage lors de la prochaine exécution, sans ajouter de doublons.

Le maximum est de 100 pages par recherche. Si cette limite ou la limite de pagination du site empêche d'atteindre la date de reprise, le job échoue et la date de dernière collecte de l'entreprise n'avance pas. Examiner les journaux et traiter ce cas avant de considérer la couverture comme complète. Le script n'actualise pas `avis_6_mois`, `pages_6_mois` ou `couverture_complete` : ces indicateurs du corpus initial doivent être recalculés séparément à partir des avis en base.

Une collecte planifiée peut démarrer en retard ou être omise par GitHub. La reprise par date permet de récupérer les jours manqués tant que les pages restent accessibles. La collecte dépend aussi de la disponibilité et des filtres de Trustpilot.

## Exécution locale

Depuis la racine du dépôt, avec `DATABASE_URL` dans `.env` :

```powershell
python -m scripts.collecte_quotidienne_supabase --shard 0 --shards 2
python -m scripts.collecte_quotidienne_supabase --shard 1 --shards 2
```

Les deux commandes couvrent toutes les entreprises. Une seule commande avec `--shard 0 --shards 1` couvre aussi tout le plan.

## Reprise après une demande de connexion

Quand Trustpilot demande une connexion avant la date de reprise, les pages déjà lues restent en base. La date de l’entreprise reste inchangée. Après le passage du lot concerné, reprendre localement les domaines en échec avec le profil Chrome dédié à Trustpilot. Fermer au préalable la fenêtre qui utilise ce profil.

```powershell
python -m scripts.collecte_quotidienne_supabase --domaine blablacar.com --profile-dir data/chrome_trustpilot_profile
```

Répéter `--domaine` pour plusieurs entreprises en utilisant leurs domaines sans suffixe de note. La commande reprend depuis la première page et vérifie toutes les notes prévues par le CSV. Le profil reste sur la machine. Une fois la reprise terminée, la collecte planifiée utilise la nouvelle date et conserve un jour de recouvrement.
