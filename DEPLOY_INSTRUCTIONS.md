# Déploiement Gratuit sur Notion

Pour héberger ce bot gratuitement 24/7, je te recommande **Render.com**.

## Étape 1 : Préparer
Le code est déjà prêt. Tu as juste besoin de ce dossier.
Idéalement, mets ce code sur **GitHub** (crée un repo privé "lecture-bot" et glisse les fichiers dedans).

## Étape 2 : Configurer Render
1. Crée un compte sur [Render.com](https://render.com) (Gratuit).
2. Clique sur **"New +"** > **"Web Service"**.
3. Connecte ton GitHub et choisis ton repo "lecture-bot".
4. Configuraion :
   - **Name**: lecture-bot (ou ce que tu veux)
   - **Region**: Frankfurt (proche de nous)
   - **Branch**: main
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
   - **Instance Type**: Free

## Étape 3 : Les Clés Secrètes
Sur la page de création Render, cherche la section **"Environment Variables"** (Advanced).
Ajoute tes 4 clés ici (copie-les depuis ton fichier `.env` local) :

| Key | Value |
|-----|-------|
| `TELEGRAM_TOKEN` | `8270...` |
| `GEMINI_API_KEY` | `AIza...` |
| `NOTION_TOKEN` | `ntn_...` |
| `NOTION_PAGE_ID` | `2f42...` |

Clique sur **"Create Web Service"**.

## Étape 4 : Le Secret pour le "Gratuit à vie"
Le plan gratuit de Render "s'endort" après 15 minutes d'inactivité. Pour le garder éveillé :
1. Crée un compte gratuit sur [UptimeRobot.com](https://uptimerobot.com).
2. Ajoute un "New Monitor".
   - Type : HTTP(s)
   - Name : Mon Bot
   - URL : L'adresse `https://lecture-bot.onrender.com` que Render t'a donnée.
   - Interval : 5 minutes.
3. Ça va "pinger" ton bot toutes les 5 min et l'empêcher de dormir. C'est tout ! 🎉
