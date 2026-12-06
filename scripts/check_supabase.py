"""Teste la connexion à la base Supabase. Lancer : python scripts/check_supabase.py"""
import os

import psycopg
from dotenv import load_dotenv

load_dotenv(override=True)
url = os.getenv("DATABASE_URL")

if not url or "XXXXXXXX" in url:
    raise SystemExit("❌ DATABASE_URL manquant : remplis ton fichier .env")

with psycopg.connect(url) as conn:
    version = conn.execute("select version()").fetchone()[0]
    # Évite les caractères Unicode non pris en charge par la console Windows.
    print("[OK] Connexion Supabase :", version.split(",")[0])
    database, user = conn.execute("select current_database(), current_user").fetchone()
    companies = conn.execute("select count(*) from public.entreprises").fetchone()[0]
    reviews = conn.execute("select count(*) from public.avis").fetchone()[0]
    print(f"[OK] Base={database} utilisateur={user}")
    print(f"[OK] entreprises={companies} avis={reviews}")
