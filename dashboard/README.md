# Dashboard FirmFactor

## Lancer

Depuis la racine du projet :

```powershell
pip install -r requirements.txt
streamlit run dashboard/streamlit_app.py
```

Le dashboard lit `DATABASE_URL` depuis `.env` et se connecte à PostgreSQL Supabase en lecture seule. La chaîne recommandée est la **Session pooler** copiée depuis le bouton **Connect** de Supabase.

Si Supabase n’est pas encore accessible, l’application utilise automatiquement le dernier fichier local `data/**/avis_6mois.csv` trouvé, quand il existe.

## Déployer sur Streamlit Community Cloud

1. Ouvrir [share.streamlit.io](https://share.streamlit.io) et se connecter avec GitHub.
2. Cliquer sur **New app** et sélectionner le dépôt `Warren27026/FirmFactor`, la branche `main` et le fichier `dashboard/streamlit_app.py`.
3. Dans **Advanced settings → Secrets**, ajouter :

```toml
DATABASE_URL = "postgresql://postgres.[PROJECT-REF]:[MOT-DE-PASSE]@[POOLER-HOST]:6543/postgres?sslmode=require"
```

Utiliser la chaîne **Session pooler** fournie par Supabase, en remplaçant les valeurs entre crochets. Ne jamais copier le fichier `.env` dans Streamlit Cloud ni dans GitHub.

L’application accepte `DATABASE_URL` depuis les secrets Streamlit en ligne et depuis `.env` en local.

## Écrans

- indicateurs globaux : entreprises, avis, note moyenne, part négative et taux de réponse ;
- comparaison des entreprises et répartition par secteur ;
- évolution mensuelle de la note ;
- classement avec couverture et dernière date de collecte ;
- exploration filtrée des avis et recherche plein texte.

La clé `service_role` ne doit jamais être utilisée dans le navigateur ou publiée dans le dépôt. Le tableau de bord doit rester côté serveur avec une connexion protégée.
