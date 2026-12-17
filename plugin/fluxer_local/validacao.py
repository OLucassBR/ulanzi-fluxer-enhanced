"""Regras puras de seleção de itens e confirmação por estado observado."""
from dataclasses import dataclass

VOZ = ("mute", "unmute", "toggle-mute", "deafen", "undeafen", "toggle-deafen")
CONECTADO = "conectado (menu)"


@dataclass(frozen=True)
class Alvo:
    acao: str
    campo: str
    valor: str
    ident: int | None = None


def resolver(e, comando):
    if comando not in VOZ or e["chamada"] != CONECTADO:
        raise ValueError("Comando de voz inválido ou chamada não confirmada")
    if e["microfone"] not in ("ativo", "silenciado") or e["ensurdecimento"] not in ("ativo", "inativo"):
        raise ValueError("Voz desconhecida")
    if comando.endswith("mute"):
        mutar = comando == "mute" or (comando == "toggle-mute" and e["microfone"] == "ativo")
        acao, campo = ("mutar" if mutar else "desmutar"), "microfone"
        valor = "silenciado" if mutar else "ativo"
    else:
        ligar = comando == "deafen" or (comando == "toggle-deafen" and e["ensurdecimento"] == "inativo")
        acao, campo = ("ensurdecer" if ligar else "desensurdecer"), "ensurdecimento"
        valor = "ativo" if ligar else "inativo"
    if e[campo] == valor:
        return Alvo(acao, campo, valor)
    item = e["ações"].get(acao)
    if not item or item["habilitada"] is not True or type(item["id"]) is not int or item["id"] <= 0:
        raise ValueError("Item ausente, ambíguo ou desabilitado")
    if item["tipo"] != "normal":
        raise ValueError("Tipo de item inesperado")
    return Alvo(acao, campo, valor, item["id"])


def conferir(alvo, antes, depois):
    return (all(antes[k]==depois[k] for k in ("chamada","canal","presença"))
            and depois[alvo.campo]==alvo.valor)
