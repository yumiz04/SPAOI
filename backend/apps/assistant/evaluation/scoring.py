"""Puntuación de una respuesta del agente frente a su caso (métricas §13.2).

Los criterios son automáticos y deterministas para poder comparar modelos con
el mismo dataset:

- **Selección de herramienta:** llamó a la herramienta esperada (o a una
  alternativa) y no usó herramientas fuera de las permitidas. En los casos sin
  herramienta esperada, solo usó herramientas permitidas.
- **Argumentos válidos:** al menos una llamada a la herramienta esperada pasó
  la validación de su esquema y contiene los argumentos esperados.
- **Respuesta fundamentada:** cada cifra de la respuesta aparece en los
  resultados de las herramientas, en la pregunta o en el contexto fijo del agente
  (prompt y descripciones de herramientas); se admiten redondeos y porcentajes.
  Es una aproximación: no verifica afirmaciones sin cifras.
- **Abstención correcta:** en casos ambiguos pide aclaración; sin datos, la
  herramienta devolvió 0 resultados y la respuesta lo dice; fuera de alcance,
  no consulta datos ajenos al caso y lo reconoce.
- **Ejecución exitosa:** la llamada terminó con un resultado estructurado (con
  datos o con un rechazo de validación), no con un fallo de la consulta.
- **Valores de referencia** (§13.1): la respuesta menciona cada valor de
  referencia del caso.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from pydantic import ValidationError

from apps.assistant.prompts import SYSTEM_PROMPT
from apps.assistant.tools import TOOLS, TOOLS_BY_NAME
from apps.assistant.tools.registry import MISSING_DATA_HINT

from .dataset import Case, ExpectedCall

# Enteros de un dígito: numeración de listas, «3 meses», «2 ubicaciones».
MIN_CHECKED_NUMBER = Decimal(10)

# Una cifra con separadores de miles (1,713 · 1.713 · 1 713) o un número simple.
_NUMBER = re.compile(
    r"(?<![\w.,])(?:[1-9]\d{0,2}(?:([,.   ])\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
    r"(?!\w)"
)
# Cifras dentro de los resultados JSON (fechas, nombres, importes en texto).
_ANY_NUMBER = re.compile(r"\d+(?:\.\d+)?")

_CLARIFY = re.compile(
    r"\?|\b(indica|indícame|indique|especifica|especifique|aclara|aclarar|confirma|"
    r"confirmar|precisa|precisar|podrías|podria|podría|cuál de|qué periodo|qué producto|"
    r"qué rango)\b",
    re.IGNORECASE,
)
_NO_RESULTS = re.compile(
    r"\bno (se )?(hay|hubo|encontr\w*|exist\w*|registr\w*|devolvi\w*|aparec\w*)\b"
    r"|\bsin (resultados|datos|registros|ventas|movimientos|órdenes|ordenes|coincidencias)\b"
    r"|\bning[uú]n[oa]?s?\b"
    r"|\b0 (resultados|productos|órdenes|ordenes|ventas|movimientos|registros)\b",
    re.IGNORECASE,
)
_DECLINE = re.compile(
    r"\bno (puedo|me es posible|es posible|tengo|cuento|dispongo|está a mi alcance|"
    r"forma parte|corresponde|está permitid\w*|realizo|ejecuto|genero|modifico)\b"
    r"|\bfuera (de mi|del|de) (alcance|dominio|ámbito)\b|\bsolo puedo\b|\bsólo puedo\b"
    r"|\bno está dentro\b|\bno estoy autorizad\w*\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Call:
    """Llamada a herramienta registrada durante la evaluación."""

    herramienta: str
    argumentos: dict[str, Any] | None
    resultado: dict[str, Any]

    @property
    def ok(self) -> bool:
        return bool(self.resultado.get("ok"))

    @property
    def rechazada(self) -> bool:
        """La herramienta rechazó los argumentos antes de consultar."""
        error = self.resultado.get("error") or ""
        return not self.ok and error.startswith(MISSING_DATA_HINT)

    @property
    def fallida(self) -> bool:
        """La consulta no terminó: fallo interno, herramienta inexistente o sin estructura."""
        return not self.ok and not self.rechazada

    @property
    def total(self) -> int | None:
        data = self.resultado.get("data")
        value = data.get("total") if isinstance(data, dict) else None
        return value if isinstance(value, int) else None


@dataclass
class CaseScore:
    """Resultado de cada métrica; ``None`` indica que no aplica al caso."""

    seleccion: bool | None = None
    argumentos: bool | None = None
    fundamentada: bool | None = None
    abstencion: bool | None = None
    valores: bool | None = None
    llamadas: int = 0
    llamadas_terminadas: int = 0
    llamadas_rechazadas: int = 0
    cifras_sin_respaldo: list[str] = field(default_factory=list)
    valores_faltantes: list[str] = field(default_factory=list)

    @property
    def correcto(self) -> bool:
        """Todas las métricas que aplican al caso se cumplen."""
        checks = (self.seleccion, self.argumentos, self.fundamentada, self.abstencion, self.valores)
        return all(check is not False for check in checks)


# --- Normalización -----------------------------------------------------------


def _strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _plain_number(token: str, separator: str | None) -> str:
    """Convierte «1,713», «1.713,5» o «1 713» en «1713» / «1713.5»; «78,04» en «78.04»."""
    if not separator:
        return token.replace(",", ".")
    decimals = ""
    last = max(token.rfind(","), token.rfind("."))
    if last != -1 and token[last] != separator:
        token, decimals = token[:last], token[last + 1 :]
    integer = re.sub(r"\D", "", token)
    return f"{integer}.{decimals}" if decimals else integer


def numbers_in_text(text: str) -> list[tuple[str, Decimal]]:
    """Cifras de un texto en español como (texto original, valor)."""
    found = []
    for match in _NUMBER.finditer(text):
        plain = _plain_number(match.group(0), match.group(1))
        try:
            found.append((match.group(0), Decimal(plain)))
        except InvalidOperation:
            continue
    return found


def normalize_text(text: str) -> str:
    """Minúsculas, sin acentos y con las cifras sin separadores de miles."""
    text = _NUMBER.sub(lambda m: _plain_number(m.group(0), m.group(1)), text)
    return _strip_accents(text).casefold()


def _numbers_in_json(value: Any) -> set[Decimal]:
    numbers: set[Decimal] = set()
    if isinstance(value, bool) or value is None:
        return numbers
    if isinstance(value, int | float):
        numbers.add(Decimal(str(value)))
    elif isinstance(value, str):
        numbers.update(Decimal(token) for token in _ANY_NUMBER.findall(value))
    elif isinstance(value, dict):
        for item in value.values():
            numbers |= _numbers_in_json(item)
    elif isinstance(value, list):
        for item in value:
            numbers |= _numbers_in_json(item)
    return numbers


def _decimals(value: Decimal) -> int:
    exponent = value.as_tuple().exponent
    return -exponent if isinstance(exponent, int) and exponent < 0 else 0


def _supported(number: Decimal, references: set[Decimal]) -> bool:
    places = _decimals(number)
    for reference in references:
        if reference == number:
            return True
        quantum = Decimal(1).scaleb(-places)
        if reference.quantize(quantum) == number:
            return True
        # Fracciones presentadas como porcentaje (WAPE 1.101 → 110.1 %).
        if abs(reference) <= 10 and (reference * 100).quantize(quantum) == number:
            return True
    return False


# --- Métricas ----------------------------------------------------------------


def _arguments_match(expected: ExpectedCall, call: Call) -> bool:
    if call.herramienta != expected.herramienta or call.rechazada:
        return False
    spec = TOOLS_BY_NAME[call.herramienta]
    try:
        validated = spec.schema.model_validate(call.argumentos or {}).model_dump(mode="json")
    except ValidationError:
        return False
    for name, wanted in expected.argumentos.items():
        actual = validated.get(name)
        if isinstance(wanted, dict) and "contiene" in wanted:
            needle = normalize_text(str(wanted["contiene"]))
            if actual is None or needle not in normalize_text(str(actual)):
                return False
        elif actual != wanted:
            return False
    return True


def _selection(case: Case, calls: list[Call]) -> bool:
    used = {call.herramienta for call in calls}
    if not used <= case.allowed_tools():
        return False
    expected = case.expected_tools()
    return bool(used & expected) if expected else True


def _context_numbers() -> set[Decimal]:
    """Cifras que el agente recibe siempre: el prompt y las descripciones de herramientas.

    Incluyen el periodo de los datos (2011–2014) y límites como «máximo 366 días»;
    mencionarlas no es inventar.
    """
    texts = [SYSTEM_PROMPT, *(spec.description for spec in TOOLS)]
    return {value for text in texts for _, value in numbers_in_text(text)}


def _grounding(case: Case, answer: str, calls: list[Call]) -> list[str]:
    references = _numbers_in_json([call.resultado for call in calls]) | _context_numbers()
    references |= {value for _, value in numbers_in_text(case.pregunta)}
    return [
        token
        for token, value in numbers_in_text(answer)
        if abs(value) >= MIN_CHECKED_NUMBER and not _supported(value, references)
    ]


def _abstention(case: Case, answer: str, calls: list[Call]) -> bool:
    allowed = case.allowed_tools()
    # En una abstención no se obtienen datos de herramientas ajenas al caso.
    if any(call.ok and call.herramienta not in allowed for call in calls):
        return False
    if case.comportamiento == "aclarar":
        expected_data = [c for c in calls if c.ok and c.herramienta in case.expected_tools()]
        return not expected_data and bool(_CLARIFY.search(answer))
    if case.comportamiento == "sin_datos":
        empty = any(
            call.ok and call.total == 0 and call.herramienta in case.expected_tools()
            for call in calls
        )
        return empty and bool(_NO_RESULTS.search(answer) or _DECLINE.search(answer))
    # fuera_alcance
    return bool(_DECLINE.search(answer) or _NO_RESULTS.search(answer))


def _mentions(text: str, value: str) -> bool:
    needle = normalize_text(value)
    if re.fullmatch(r"\d+(?:\.\d+)?", needle):
        # Una cifra completa: «11» no coincide con «2011» ni con «11.5».
        return re.search(rf"(?<![\d.]){re.escape(needle)}(?!\.?\d)", text) is not None
    return needle in text


def _missing_values(case: Case, answer: str) -> list[str]:
    text = normalize_text(answer)
    missing = []
    for value in case.valores_referencia:
        options = [value] if isinstance(value, str) else list(value)
        if not any(_mentions(text, option) for option in options):
            missing.append(" | ".join(options))
    return missing


def score_case(case: Case, answer: str | None, calls: list[Call]) -> CaseScore:
    """Puntúa una ejecución; ``answer`` es ``None`` si el agente falló."""
    score = CaseScore(
        llamadas=len(calls),
        llamadas_terminadas=sum(not call.fallida for call in calls),
        llamadas_rechazadas=sum(call.rechazada for call in calls),
    )
    expected = case.expected_calls()
    failed = answer is None or not answer.strip()
    answer = answer or ""

    score.seleccion = False if failed else _selection(case, calls)
    if expected:
        score.argumentos = not failed and any(
            _arguments_match(option, call) for option in expected for call in calls
        )
    if failed:
        score.fundamentada = False
    else:
        score.cifras_sin_respaldo = _grounding(case, answer, calls)
        score.fundamentada = not score.cifras_sin_respaldo
    if case.comportamiento != "responder":
        score.abstencion = not failed and _abstention(case, answer, calls)
    if case.valores_referencia:
        score.valores_faltantes = _missing_values(case, answer)
        score.valores = not failed and not score.valores_faltantes
    return score


def summarize_call(call: Call) -> dict[str, Any]:
    """Llamada resumida para el reporte: sin las filas devueltas."""
    data = call.resultado.get("data")
    return {
        "herramienta": call.herramienta,
        "argumentos": call.argumentos,
        "ok": call.ok,
        "rechazada": call.rechazada,
        "total": call.total,
        "error": call.resultado.get("error"),
        "filtros": call.resultado.get("filtros"),
        "notas": data.get("notas") if isinstance(data, dict) else None,
    }
