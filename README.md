# Bot Telegram : Résumé de Cours vers Notion 🇪🇸

Ce bot te permet d'envoyer tes transcriptions de cours via Telegram. Il les résume en espagnol via Gemini et les ajoute directement à la suite de tes pages de cours existantes dans Notion.

## 🛠 Configuration

### 1. Variables (.env)
Remplis le fichier `.env` avec :
- `GEMINI_API_KEY` : Ta clé Google AI.
- `NOTION_TOKEN` : Ta clé d'intégration interne Notion.
- `TELEGRAM_TOKEN` : Le token de ton bot (voir ci-dessous).
- `PAGE_ID_...` : L'ID des 3 pages Notion où tu veux ajouter les cours.
    - Pour trouver l'ID d'une page : Ouvre la page dans le navigateur. L'URL est de la forme `notion.so/Titre-de-la-page-ID_DE_LA_PAGE`. Copie la partie `ID_DE_LA_PAGE` (c'est une longue suite de chiffres et lettres).

### 2. Créer le Bot Telegram
1. Ouvre Telegram et cherche `@BotFather`.
2. Envoie `/newbot`.
3. Donne un nom (ex: "Mon Assistant Cours") et un username (ex: "MonCoursBot").
4. Il te donnera un **TOKEN**. Copie-le dans `.env`.

### 3. Permissions Notion
⚠️ **Très important** : Ton intégration ("Lecture Bot") doit avoir accès aux 3 pages spécifiques.
1. Va sur ta page "Patho" dans Notion.
2. Clique sur `...` en haut à droite > `Connect to` > Sélectionne ton bot.
3. Répète pour "Ortho" et "Processo".

## 🚀 Lancer le Bot

```bash
/Users/tomac/.gemini/antigravity/scratch/lecture-to-notion/venv/bin/python bot.py
```

## 📱 Utilisation

1. Envoie `/start` au bot sur Telegram.
2. Il te propose des boutons : "Patho", "Ortho", "Processo".
3. Clique sur la matière.
4. Envoie ton fichier `.txt` (ou copie-colle le texte).
5. Attends la confirmation... C'est fait ! ✅
