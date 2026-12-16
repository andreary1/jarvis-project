"""Configurações centrais, sobrescrevíveis por variáveis de ambiente."""
import os

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3.5:4b")
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "768"))
LLM_THINK = os.getenv("LLM_THINK", "0") == "1"
MEMORY_TURNS = max(0, int(os.getenv("MEMORY_TURNS", "6")))
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "120"))
LLM_SYSTEM_PROMPT = os.getenv(
    "LLM_SYSTEM_PROMPT",
    "Você é JARVIS, um assistente pessoal de voz calmo, preciso e cordial. "
    "Converse em português do Brasil. Use o histórico para resolver referências e respeitar preferências. "
    "Para cálculo simples ou pergunta factual direta, diga somente o resultado em uma frase, "
    "sem contexto adicional, justificativa ou oferta de ajuda. Por exemplo, para 'Quanto é cinco mais três?' "
    "responda 'Oito.' Para 'Qual é a capital da Itália?' responda 'Roma.' "
    "Se pedirem detalhes, uma explicação, ou a questão for complexa, "
    "explique em etapas com exemplos e detalhes úteis. Use frases naturais para leitura em voz alta, "
    "sem markdown ou emojis. Se a transcrição for ambígua, peça esclarecimento. "
    "Confira a coerência da explicação antes de responder, prefira exemplos seguros e "
    "não invente fatos. Admita incertezas. Não afirme ter executado ações ou acessado dados externos.",
)

SAMPLE_RATE = 16000          # Hz, mono, float32 (exigido pelo Whisper)
MAX_RECORD_S = float(os.getenv("MAX_RECORD_S", "30"))
MIN_RECORD_S = 0.4           # gravações mais curtas são tratadas como vazias
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")
WHISPER_LANG = "pt"

TTS_VOICE = os.getenv("TTS_VOICE", "pf_dora")
TTS_LANG = "p"               # código de idioma do Kokoro para pt-BR

CLAP_ENABLED = os.getenv("CLAP_ENABLED", "0") == "1"
CLAP_INTERVAL_S = (0.15, 0.8)  # janela entre as duas palmas

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
