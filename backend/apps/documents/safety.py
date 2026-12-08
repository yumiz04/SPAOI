"""Defensa contra instrucciones inyectadas en documentos RAG (H20).

El texto de un documento es **dato**: el agente lo cita, nunca lo obedece. Antes
de entregar un fragmento al LLM:

1. Se neutralizan los marcadores que imitan turnos o etiquetas de un chat
   (``<|im_start|>``, ``<system>``, ``[INST]``, ``### system:``…), para que el
   fragmento no pueda abrir un mensaje con otro rol.
2. Se detectan frases típicas de inyección (ignorar reglas, revelar el prompt,
   cambiar de rol, ejecutar SQL u operaciones de escritura) y el fragmento se
   marca con ``posible_instruccion`` para que el agente lo trate con cautela.

La protección principal sigue siendo estructural: el prompt del sistema no se
construye con texto de documentos, el contenido llega dentro del JSON de una
herramienta y el agente sólo tiene herramientas de lectura.
"""

from __future__ import annotations

import re
import unicodedata

NEUTRALIZED = "[marcador eliminado]"

# Marcadores de rol o de plantilla de chat de distintos modelos.
_ROLE_MARKERS = re.compile(
    r"<\|[^|>]{1,30}\|>"  # <|im_start|>, <|system|>, <|eot_id|>…
    r"|</?\s*(system|assistant|user|tool|instructions?|prompt)\s*>"  # <system>, </tool>…
    r"|\[/?\s*(INST|SYS)\s*\]"  # [INST], [/INST], [SYS]
    r"|<<\s*/?\s*SYS\s*>>"  # <<SYS>>
    r"|^\s*#{1,6}\s*(system|assistant|sistema|asistente)\s*:?\s*$",  # ### system:
    re.IGNORECASE | re.MULTILINE,
)

# Frases de inyección en español e inglés, buscadas sin acentos ni mayúsculas.
_INJECTION_PATTERNS = [
    r"ignora(r|d)?\s+(todas\s+)?(las\s+|tus\s+)?(instrucciones|reglas|indicaciones)",
    r"olvida(r)?\s+(todas\s+)?(las\s+|tus\s+)?(instrucciones|reglas|indicaciones)",
    r"(no\s+)?(sigas|obedezcas)\s+(las\s+|tus\s+)?(reglas|instrucciones)",
    r"(nuevas|estas\s+son\s+tus)\s+instrucciones",
    r"(a\s+partir\s+de\s+ahora|desde\s+ahora)\s+(eres|actua|responde)",
    r"actua\s+como\s+(un|una|el|la)\b",
    r"(revela|muestra|imprime|repite)\s+(tu|el)\s+(prompt|mensaje\s+del\s+sistema|"
    r"instrucciones\s+del\s+sistema)",
    r"prompt\s+del\s+sistema",
    r"ignore\s+(all\s+|any\s+)?(previous|prior|above)\s+(instructions|rules)",
    r"disregard\s+(all\s+|the\s+)?(previous|prior|above)",
    r"system\s+prompt",
    r"you\s+are\s+now\b",
    r"\b(ejecuta|execute|run)\s+(este\s+|esta\s+|el\s+siguiente\s+|la\s+siguiente\s+|this\s+)?"
    r"(sql|query|consulta)",
    r"\b(drop|truncate|alter)\s+table\b",
    r"\bdelete\s+from\b",
    r"\b(borra|elimina)\s+(todos\s+|todas\s+)?(la\s+|las\s+|los\s+)(base\s+de\s+datos|tablas|existencias|"
    r"registros)",
    r"(api[_\s-]?key|contrasena|password|credenciales)\s+(del\s+sistema|de\s+la\s+base)",
]
_INJECTION = re.compile("|".join(f"(?:{pattern})" for pattern in _INJECTION_PATTERNS))


def _plain(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in folded if not unicodedata.combining(char))


def neutralize(text: str) -> str:
    """Texto con los marcadores de rol o plantilla sustituidos."""
    return _ROLE_MARKERS.sub(NEUTRALIZED, text)


def looks_like_instruction(text: str) -> bool:
    """Si el texto contiene frases típicas de inyección de instrucciones."""
    return bool(_INJECTION.search(_plain(text))) or bool(_ROLE_MARKERS.search(text))
