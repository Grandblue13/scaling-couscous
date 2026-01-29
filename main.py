import os
import sys
from datetime import datetime
import google.generativeai as genai
from notion_client import Client
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

# Configuration
NOTION_TOKEN = os.getenv("NOTION_TOKEN")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def check_config():
    missing = []
    if not NOTION_TOKEN: missing.append("NOTION_TOKEN")
    if not NOTION_DATABASE_ID: missing.append("NOTION_DATABASE_ID")
    if not GEMINI_API_KEY: missing.append("GEMINI_API_KEY")
    
    if missing:
        print("❌ Erreur : Variables d'environnement manquantes :")
        for m in missing:
            print(f"   - {m}")
        print("\nVeuillez remplir le fichier .env avec vos clés.")
        sys.exit(1)

def summarize_lecture(text_content):
    """
    Utilise Gemini pour résumer le texte et extraire les points d'examen.
    """
    print("🤖 Génération du résumé avec Gemini...")
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-1.5-flash') # Modèle rapide et efficace

    prompt = f"""
    Tu es un assistant étudiant expert. Voici la transcription brute d'un cours.
    Ton objectif est de créer une note de cours structurée pour Notion.
    
    Format attendu (en Markdown) :
    
    # Résumé Détaillé
    [Un résumé complet du cours, structuré par thèmes si possible]
    
    # 🚨 Points Clés pour l'Examen
    - [Point important mentionné par le prof]
    - [Définition à connaître par cœur]
    - [Sujet sur lequel le prof a insisté]
    
    # Plan du cours
    1. [Section 1]
    2. [Section 2]
    
    ---
    Voici la transcription :
    {text_content}
    """
    
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        print(f"❌ Erreur lors de la génération du résumé : {e}")
        sys.exit(1)

def create_notion_blocks_from_text(text):
    """
    Convertit le texte markdown simple en blocs Notion (simplifié).
    Notion a une limite de 2000 caractères par bloc de texte.
    """
    blocks = []
    # Découpage simple par paragraphes pour éviter les blocs trop gros
    paragraphs = text.split('\n\n')
    
    for p in paragraphs:
        if not p.strip():
            continue
            
        # Gestion basique des titres (si la ligne commence par #)
        if p.startswith('# '):
            blocks.append({
                "object": "block",
                "type": "heading_1",
                "heading_1": {"rich_text": [{"type": "text", "text": {"content": p[2:].strip()}}]}
            })
        elif p.startswith('## '):
            blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {"rich_text": [{"type": "text", "text": {"content": p[3:].strip()}}]}
            })
        elif p.startswith('### '):
            blocks.append({
                "object": "block",
                "type": "heading_3",
                "heading_3": {"rich_text": [{"type": "text", "text": {"content": p[4:].strip()}}]}
            })
        else:
            # Texte normal (tronqué à 2000 chars si nécessaire, rare pour un paragraphe)
            content = p.strip()[:2000]
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": [{"type": "text", "text": {"content": content}}]}
            })
            
    return blocks

def send_to_notion(title, summary_text):
    """
    Crée une nouvelle page dans la base de données Notion.
    """
    print("📝 Envoi vers Notion...")
    notion = Client(auth=NOTION_TOKEN)
    
    children_blocks = create_notion_blocks_from_text(summary_text)
    
    try:
        notion.pages.create(
            parent={"database_id": NOTION_DATABASE_ID},
            properties={
                "Name": {"title": [{"text": {"content": title}}]},
                "Date": {"date": {"start": datetime.now().isoformat()}},
                "Sujet": {"rich_text": [{"text": {"content": "Résumé Automatique"}}]},
            },
            children=children_blocks
        )
        print("✅ Succès ! La note de cours a été créée dans Notion.")
    except Exception as e:
        print(f"❌ Erreur Notion : {e}")

def main():
    check_config()
    
    # 1. Lire le fichier de transcription
    # Pour l'instant, on cherche un fichier .txt dans le dossier courant ou on demande input
    files = [f for f in os.listdir('.') if f.endswith('.txt') and f != 'requirements.txt']
    
    transcript_content = ""
    file_path = ""
    
    if len(files) == 1:
        file_path = files[0]
        print(f"📂 Fichier trouvé : {file_path}")
        with open(file_path, 'r', encoding='utf-8') as f:
            transcript_content = f.read()
    elif len(files) > 1:
        print("Plusieurs fichiers .txt trouvés. Quel fichier voulez-vous traiter ?")
        for i, f in enumerate(files):
            print(f"{i+1}. {f}")
        choice = int(input("Numéro : ")) - 1
        file_path = files[choice]
        with open(file_path, 'r', encoding='utf-8') as f:
            transcript_content = f.read()
    else:
        print("❌ Aucun fichier .txt trouvé dans le dossier.")
        print("Veuillez coller votre transcription ci-dessous (terminez par Ctrl+D ou une ligne vide puis Entrée deux fois):")
        lines = []
        try:
            while True:
                line = input()
                if not line: break
                lines.append(line)
        except EOFError:
            pass
        transcript_content = "\n".join(lines)
        file_path = "Transcription Manuelle"

    if not transcript_content.strip():
        print("❌ Transcription vide.")
        return

    # 2. Résumer
    summary = summarize_lecture(transcript_content)
    
    # 3. Envoyer à Notion
    title = f"Cours du {datetime.now().strftime('%d/%m/%Y')} - {file_path}"
    send_to_notion(title, summary)

if __name__ == "__main__":
    main()
