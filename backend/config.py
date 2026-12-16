"""Configurações centrais, sobrescrevíveis por variáveis de ambiente."""
import os

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "gemma4:e2b")
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "120"))
LLM_SYSTEM_PROMPT = os.getenv(
    "LLM_SYSTEM_PROMPT",
    "Você é o JARVIS, um assistente de voz. Responda sempre em português do Brasil, "
    "em no máximo 2 frases curtas (até 30 palavras no total), sem markdown, listas ou emojis.",
)

SAMPLE_RATE = 16000          # Hz, mono, float32 (exigido pelo Whisper)
MAX_RECORD_S = float(os.getenv("MAX_RECORD_S", "30"))
MIN_RECORD_S = 0.4           # gravações mais curtas são tratadas como vazias
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")
WHISPER_LANG = "pt"

TTS_VOICE = os.getenv("TTS_VOICE", "pf_dora")
TTS_LANG = "p"               # código de idioma do Kokoro para pt-BR

CLAP_ENABLED = os.getenv("CLAP_ENABLED", "0") == "1"
CLAP_INTERVAL_S = (0.15, 0.8)  # janela entre as duas palmas

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
