import os
import re
from notion_client import Client
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
NOTION_TOKEN = os.getenv("NOTION_TOKEN")
NOTION_PAGE_ID = os.getenv("NOTION_PAGE_ID")

def parse_rich_text(text):
    """Parse simple markdown bold (**text**) into Notion rich_text objects."""
    # Split by **bold**
    parts = re.split(r'(\*\*.*?\*\*)', text)
    rich_text = []
    
    for part in parts:
        if part.startswith('**') and part.endswith('**') and len(part) > 4:
            content = part[2:-2]
            rich_text.append({
                "type": "text", 
                "text": {"content": content},
                "annotations": {"bold": True}
            })
        else:
            if part: # Skip empty strings
                rich_text.append({
                    "type": "text", 
                    "text": {"content": part}
                })
    if not rich_text:
        return [{"type": "text", "text": {"content": text}}]
    return rich_text

def text_to_blocks(text):
    """Convertit du texte markdown simple en blocs Notion avec formattage de base."""
    blocks = []
    lines = text.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        if line.startswith('### '):
             blocks.append({
                "object": "block",
                "type": "heading_3",
                "heading_3": {"rich_text": parse_rich_text(line[4:].strip())}
            })
        elif line.startswith('## '): # Support H2 as H2
             blocks.append({
                "object": "block",
                "type": "heading_2",
                "heading_2": {"rich_text": parse_rich_text(line[3:].strip())}
            })
        elif line.startswith('# '): # Support H1 as H1
             blocks.append({
                "object": "block",
                "type": "heading_1",
                "heading_1": {"rich_text": parse_rich_text(line[2:].strip())}
            })
        elif line.startswith('- ') or line.startswith('* '):
             blocks.append({
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {"rich_text": parse_rich_text(line[2:].strip())}
            })
        elif line.startswith('> '):
             blocks.append({
                "object": "block",
                "type": "quote",
                "quote": {"rich_text": parse_rich_text(line[2:].strip())}
            })
        elif line.startswith('---'):
             blocks.append({"object": "block", "type": "divider", "divider": {}})
        else:
             content = line[:2000]
             blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": parse_rich_text(content)}
            })
    return blocks

def find_or_create_section(client, page_id, section_title):
    """
    Cherche un Toggle Heading (H1, H2 ou H3) avec le titre donné.
    Si non trouvé, le crée en bas de page.
    """
    try:
        response = client.blocks.children.list(block_id=page_id)
        results = response.get("results", [])
        
        # Chercher un bloc existant
        for block in results:
            b_type = block.get("type")
            if b_type in ["heading_1", "heading_2", "heading_3"]:
                # Vérifier si toggleable
                if block[b_type].get("is_toggleable"):
                     text_content = block[b_type]["rich_text"][0]["text"]["content"] if block[b_type]["rich_text"] else ""
                     if section_title.lower() in text_content.lower():
                         return block["id"]
                         
        # Si non trouvé, créer une nouvelle section (Toggle Heading 1)
        print(f"Section '{section_title}' non trouvée. Création...")
        new_block = client.blocks.children.append(
            block_id=page_id,
            children=[{
                "object": "block",
                "type": "heading_1",
                "heading_1": {
                    "rich_text": [{"type": "text", "text": {"content": section_title}}],
                    "is_toggleable": True
                    # Couleur par défaut (noir)
                }
            }]
        )
        return new_block["results"][0]["id"]
        
    except Exception as e:
        print(f"Erreur recherche section: {e}")
        return None

def add_summary_to_section(section_name, summary_text):
    if not NOTION_TOKEN:
        raise ValueError("NOTION_TOKEN manquant")
    if not NOTION_PAGE_ID:
         raise ValueError("NOTION_PAGE_ID manquant")
        
    notion = Client(auth=NOTION_TOKEN)
    
    # 1. Trouver le bloc parent (Section)
    # Mapping des noms courts vers les titres réels si besoin
    # ou on utilise directement le nom donné
    section_id = find_or_create_section(notion, NOTION_PAGE_ID, section_name)
    
    if not section_id:
        return False
        
    # 2. Préparer le contenu (Toggle avec la date pour garder propre)
    date_str = datetime.now().strftime("%d/%m/%Y")
    course_toggle = {
        "object": "block",
        "type": "heading_3",
        "heading_3": {
            "rich_text": [{"type": "text", "text": {"content": f"📅 Cours du {date_str}"}}],
            "is_toggleable": True,
            "color": "default" 
        }
    }
    
    # Les blocs du résumé
    summary_blocks = text_to_blocks(summary_text)
    
    # On ajoute le résumé DANS le toggle du cours
    # Note: On ne peut pas créer le toggle ET ses enfants direct en un append si on veut nested
    # On crée d'abord le Toggle du jour DANS la section
    try:
        toggle_response = notion.blocks.children.append(
            block_id=section_id,
            children=[course_toggle]
        )
        days_toggle_id = toggle_response["results"][0]["id"]
        
        # Ensuite on ajoute le texte DANS ce toggle
        notion.blocks.children.append(
            block_id=days_toggle_id,
            children=summary_blocks
        )
        return True
    except Exception as e:
        print(f"Erreur Notion Append: {e}")
        return False
