import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def generate_spanish_summary(text_content):
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY manquante dans le fichier .env")

    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-3-flash-preview')

    prompt = f"""
    Actúa como un estudiante de honor obsesionado con la estética de Notion.
    Tu objetivo: Crear los apuntes **MÁS LIMPIOS Y ESTRUCTURADOS POSIBLES** a partir de esta transcripción.
    
    ESTILO OBLIGATORIO:
    1. **Cero bloques de texto**. Nadie quiere leer párrafos. Usa **listas de viñetas** para TODO.
    2. **Negritas inteligentes**: Pon en **negrita** las palabras clave de cada frase.
    3. **Jerarquía visual**: Usa títulos claros.
    
    Formato Markdown exacto para Notion:

    # 📌 Resumen Ejecutivo
    > [Resumen en 2 líneas máximo, dentro de una cita]

    ---
    ## 🧠 Conceptos Clave
    - **Concepto A**: Definición ultra corta.
    - **Concepto B**: Definición ultra corta.
    
    ---
    ## 📝 Notas de Clase (Puntos)
    - **Idea Principal 1**: Explicación corta.
        - Detalle importante.
    - **Idea Principal 2**: Explicación corta.
    
    ---
    ## 🚨 ZONA DE EXAMEN (Muy Importante)
    > **¡OJO!** Aquí van las pistas del profesor.
    > 1. Posible pregunta: [Pregunta]
    > 2. Tema recurrente: [Tema]
    
    Transcripción:
    {text_content}
    """

    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        print(f"Erreur Gemini: {e}")
        return "Error al generar el resumen. Inténtalo de nuevo."
