import os
import logging
import threading
from flask import Flask
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters, ConversationHandler
from dotenv import load_dotenv
import gemini_service
import notion_service
import traceback

# --- Keep Alive System (Serveur Web pour le Cloud) ---
app = Flask(__name__)

@app.route('/')
def home():
    return "🤖 Bot en ligne et actif ! (Lecture-to-Notion)"

def run_flask():
    # Le port est fourni par l'hébergeur (Render) ou 8080 par défaut
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def start_keep_alive():
    t = threading.Thread(target=run_flask)
    t.daemon = True
    t.start()
# -----------------------------------------------------

# Logging config
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

# Mapping Bouton -> Titre de la section Notion
SECTION_MAPPING = {
    "Patho": "Pathologie",
    "Processo": "Processus",
    "Osteo": "Ostéopathie"
}

# États de la conversation
CHOOSING_SUBJECT, RECEIVING_FILE = range(2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logging.info(f"Producing start for user {update.effective_user.id}")
    
    # Check if the user sent a document concurrently or implicitly
    if update.message.document:
        logging.info("User started with a document. Saving for later.")
        context.user_data['pending_file'] = update.message.document.file_id
    elif update.message.text and update.message.text.lower() not in ['/start', 'patho', 'processo', 'osteo']:
         context.user_data['pending_text'] = update.message.text

    reply_keyboard = [['Patho', 'Processo', 'Osteo']]
    await update.message.reply_text(
        "👋 Hola ! Prêt pour un nouveau résumé ?\n"
        "Choisis la section de ton cours :",
        reply_markup=ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True, resize_keyboard=True)
    )
    return CHOOSING_SUBJECT

async def subject_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    choice = update.message.text
    logging.info(f"User chose subject: {choice}")
    
    # Case-insensitive matching
    matched_key = next((key for key in SECTION_MAPPING if key.lower() == choice.lower()), None)
    
    if not matched_key:
        await update.message.reply_text("❌ Matière inconnue. Utilise les boutons ci-dessous (Patho, Processo, Osteo).")
        return CHOOSING_SUBJECT
        
    context.user_data['section_title'] = SECTION_MAPPING[matched_key]
    
    # Check if we have a pending file
    if 'pending_file' in context.user_data:
        file_id = context.user_data.pop('pending_file')
        logging.info("Processing pending file")
        file = await context.bot.get_file(file_id)
        byte_array = await file.download_as_bytearray()
        try:
             text_content = byte_array.decode('utf-8')
        except:
             try: text_content = byte_array.decode('latin-1')
             except: 
                 await update.message.reply_text("❌ Erreur encodage sur le fichier en attente. Renvoie-le stp.")
                 return RECEIVING_FILE
                 
        return await process_transcription(update, context, text_content)

    elif 'pending_text' in context.user_data:
        text_content = context.user_data.pop('pending_text')
        logging.info("Processing pending text")
        return await process_transcription(update, context, text_content)

    await update.message.reply_text(
        f"✅ Ça ira dans la section **{SECTION_MAPPING[matched_key]}**.\n"
        "Envoie ta transcription maintenant (Fichier ou Texte).",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="Markdown"
    )
    return RECEIVING_FILE

async def prompt_subject_first(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⚠️ Attends ! Choisis d'abord la matière (Patho, Processo ou Osteo) en utilisant les boutons.")
    return CHOOSING_SUBJECT

async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logging.info("Received text message")
    text_content = update.message.text
    return await process_transcription(update, context, text_content)

async def receive_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logging.info("Received document")
    doc = update.message.document
    file = await doc.get_file()
    byte_array = await file.download_as_bytearray()
    
    try:
        text_content = byte_array.decode('utf-8')
    except UnicodeDecodeError:
        try:
             text_content = byte_array.decode('latin-1')
        except:
            await update.message.reply_text("❌ Problème d'encodage. Envoie un fichier texte simple (UTF-8).")
            return RECEIVING_FILE
        
    return await process_transcription(update, context, text_content)

async def process_transcription(update: Update, context: ContextTypes.DEFAULT_TYPE, text_content):
    section_title = context.user_data.get('section_title')
    logging.info(f"Processing transcription for {section_title}, length: {len(text_content)}")
    
    status_msg = await update.message.reply_text("🇪🇸 Traduction et Résumé via Gemini en cours...")
    
    # 1. Résumé Gemini
    summary = gemini_service.generate_spanish_summary(text_content)
    
    if "Error" in summary and len(summary) < 100:
        await context.bot.edit_message_text("❌ Erreur Gemini. Vérifie ta clé API.", chat_id=update.effective_chat.id, message_id=status_msg.message_id)
        return ConversationHandler.END

    await context.bot.edit_message_text(f"📝 Résumé prêt ! Ajout dans Notion (Section {section_title})...", chat_id=update.effective_chat.id, message_id=status_msg.message_id)
    
    # 2. Notion
    try:
        success = notion_service.add_summary_to_section(section_title, summary)
        if success:
             await context.bot.edit_message_text(
                 f"✅ **Succès !**\n"
                 f"Le cours a été rangé dans la section **{section_title}**.\n"
                 f"Tu peux vérifier ta page Notion.",
                 chat_id=update.effective_chat.id, 
                 message_id=status_msg.message_id,
                 parse_mode="Markdown"
             )
        else:
             await context.bot.edit_message_text("❌ Erreur Notion. Vérifie l'ID de la page et le token.", chat_id=update.effective_chat.id, message_id=status_msg.message_id)
    except Exception as e:
        logging.error(f"Error sending to Notion: {e}")
        await context.bot.edit_message_text(f"❌ Crash Notion: {e}", chat_id=update.effective_chat.id, message_id=status_msg.message_id)

    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Annulé.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

if __name__ == '__main__':
    try:
        # Lancer le serveur web en arrière-plan
        start_keep_alive()
        
        if not TELEGRAM_TOKEN:
            print("❌ TELEGRAM_TOKEN manquant")
            exit(1)
            
        application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

        conv_handler = ConversationHandler(
            entry_points=[
                CommandHandler('start', start),
                MessageHandler(filters.ALL, start)
            ],
            states={
                CHOOSING_SUBJECT: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, subject_choice),
                    MessageHandler(filters.Document.ALL, prompt_subject_first)
                ],
                RECEIVING_FILE: [
                    MessageHandler(filters.Document.ALL, receive_document),
                    MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text)
                ],
            },
            fallbacks=[CommandHandler('cancel', cancel)]
        )

        application.add_handler(conv_handler)
        print("🤖 Bot en écoute (RESTAURÉ)...")
        application.run_polling()
    except Exception as e:
        traceback.print_exc()
