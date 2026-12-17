"""Interpretação conservadora de um retrato DBusMenu do Fluxer."""
from collections import Counter
import re
import unicodedata

INCERTO = "desconhecido"
SEM = "indisponível"
# Rótulos do renderer stable. Uma ação descreve a mudança que ainda seria feita.
GRUPOS = {
    "mutar": ("Silenciar microfone", "Mute microphone", "Silenciar micrófono"),
    "desmutar": ("Reativar microfone", "Ativar o microfone", "Unmute microphone", "Activar micrófono"),
    "ensurdecer": ("Desativar áudio", "Ensurdecer", "Deafen", "Desactivar sonido", "Ensordecer"),
    "desensurdecer": ("Reativar áudio", "Deixar de ensurdecer", "Undeafen",
                      "Activar sonido", "Dejar de ensordecer"),
    "desconectar": ("Desconectar da chamada de voz", "Desligar da voz",
                    "Disconnect from voice", "Desconectarse de la llamada de voz"),
    "presença": ("Status", "Estado"),
    "online": ("Online", "En línea"),
    "ausente": ("Inativo", "Ausente", "Idle", "Inactivo"),
    "não perturbe": ("Não perturbe", "Não incomodar", "Do not disturb", "No molestar"),
    "invisível": ("Invisível", "Invisible"),
    "configurações": ("Abrir configurações", "Abrir definições", "Open settings",
                      "Abrir ajustes", "Abrir configuración"),
}
ROTULOS = {v.casefold(): k for k, grupo in GRUPOS.items() for v in grupo}
PRESENCAS = {"online", "ausente", "não perturbe", "invisível"}
CONTROLES = {"mutar", "desmutar", "ensurdecer", "desensurdecer"}
VOZ = CONTROLES | {"desconectar"}
CANAL = re.compile(r"(?:Desconectar de|Desligar de|Disconnect from|Desconectarse de) (.+)", re.I)


def limpar(texto):
    return "".join(c for c in unicodedata.normalize("NFC", texto)
                   if unicodedata.category(c) not in ("Cc", "Cf")).strip()


def rotulo(texto):
    texto = limpar(texto)
    # DBusMenu escapa sublinhados literais e pode usar mnemônicos.
    bruto = texto
    texto = re.sub(r"__|_(?=[^_])", lambda m: "_" if m[0] == "__" else "", texto)
    chave = ROTULOS.get(texto.casefold())
    if chave:
        return chave, None
    canal = CANAL.fullmatch(texto)
    if canal:
        original = CANAL.fullmatch(bruto)
        return "desconectar", original[1].replace("__", "_") if original else canal[1]
    if re.fullmatch(r"(Mostrar( o)?|Show) Fluxer", texto, re.I):
        return "mostrar", None
    if re.fullmatch(r"(Ocultar|Hide) Fluxer", texto, re.I):
        return "ocultar", None
    return None, None


def vazio(valor=SEM):
    return dict(chamada=valor, canal=valor, microfone=valor, ensurdecimento=valor,
                presença=valor, ações={})


def interpretar(raiz):
    dados = vazio(INCERTO)
    itens = dados["ações"]
    ambiguos = set()
    nomes = []

    def registrar(nome, ident, props, pai=True):
        if nome in itens:
            ambiguos.add(nome)
        itens[nome] = {"id": ident, "habilitada": raiz[1].get("enabled", True) and pai and props.get("enabled", True),
                       "tipo": props.get("toggle-type", "normal"),
                       "toggle": props.get("toggle-state")}

    if not raiz[1].get("visible", True):
        return dados
    for ident, props, filhos in raiz[2]:
        if props.get("visible", True) is not True or props.get("type") == "separator":
            continue
        nome, canal = rotulo(props.get("label", ""))
        if nome == "presença":
            for subid, sub, netos in filhos:
                status, _ = rotulo(sub.get("label", ""))
                if (status in PRESENCAS and sub.get("visible", True) is True
                        and not sub.get("children-display") and sub.get("type") != "separator" and not netos):
                    registrar(status, subid, sub, props.get("enabled", True))
        elif nome in VOZ | {"configurações", "mostrar", "ocultar"} and not filhos and not props.get("children-display"):
            registrar(nome, ident, props)
            if canal:
                nomes.append(canal)
    # IDs repetidos mesmo em submenus privados tornam o destino inseguro.
    def ids(no):
        yield no[0]
        for filho in no[2]:
            yield from ids(filho)

    contagem = Counter(ids(raiz))
    for nome, item in itens.items():
        if contagem[item["id"]] != 1:
            item["habilitada"] = False
    for nome in ambiguos:
        itens.pop(nome, None)
    marcados = [s for s in PRESENCAS if s in itens and itens[s]["toggle"] == 1]
    if len(marcados) == 1 and not ambiguos & PRESENCAS:
        dados["presença"] = marcados[0]
    # Estes marcadores passivos validam o formato do menu fora de chamada.
    menu_conhecido = ("mostrar" in itens) != ("ocultar" in itens)
    mic = {"mutar", "desmutar"} & itens.keys()
    deaf = {"ensurdecer", "desensurdecer"} & itens.keys()
    if len(mic) == len(deaf) == 1 and "desconectar" in itens and not ambiguos & VOZ:
        dados.update(chamada="conectado (menu)", canal=nomes[0] if nomes else SEM,
                     microfone="silenciado" if "desmutar" in mic else "ativo",
                     ensurdecimento="ativo" if "desensurdecer" in deaf else "inativo")
    elif (not VOZ.intersection(itens) and not ambiguos and "configurações" in itens
          and PRESENCAS.issubset(itens) and dados["presença"] != INCERTO
          and menu_conhecido):
        dados.update(chamada="desconectado (inferido pela ausência do grupo de voz)",
                     canal=SEM, microfone=SEM, ensurdecimento=SEM)
    dados["ações"] = {k:v for k,v in itens.items() if k in CONTROLES}
    return dados


def inventario(raiz):
    # Somente o primeiro nível contém controles de voz. A verificação de IDs
    # repetidos em toda a árvore já ocorreu durante a interpretação.
    for ident, props, filhos in raiz[2]:
        nome,_ = rotulo(props.get("label",""))
        if nome in CONTROLES:
            yield dict(id=ident, nome=nome, submenu=bool(filhos or props.get("children-display")),
                       visível=raiz[1].get("visible",True) and props.get("visible",True),
                       habilitado=raiz[1].get("enabled",True) and props.get("enabled",True))
