"""Custom actions do assistente do Centro Comercial.

Cada classe é uma ação referida no domain.yml.
"""

from __future__ import annotations

import json
import random
import re
import time
from pathlib import Path
from typing import Any, Text

from rasa_sdk import Action, FormValidationAction, Tracker
from rasa_sdk.events import EventType, SlotSet
from rasa_sdk.executor import CollectingDispatcher

from actions import mall_data as M

# Estado partilhado no volume alerts/
_STATE_DIR = Path(__file__).resolve().parent.parent / "alerts"
ALERTS_FILE = _STATE_DIR / "alerts.json"
OCC_FILE = _STATE_DIR / "occupancy.json"
AGENDA_FILE = _STATE_DIR / "agenda.json"


def _read_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _norm_floor(value: Text | None) -> Text | None:
    """Normaliza um valor de piso para número ('piso 1', 'cave', 'rés do chão')."""
    if not value:
        return None
    v = value.lower().strip()
    if "cave" in v or "-1" in v:
        return "-1"
    if "rés" in v or "res do" in v:
        return "0"
    m = re.search(r"-?\d+", v)
    return m.group(0) if m else None


# Palavras que indicam que o utilizador declara onde ESTÁ (não para onde quer ir).
_PRESENCE_RE = re.compile(
    r"\b(estou|estava|fui|vim|cheguei|encontro-me|situo-me|mudei-me|passei para)\b"
    r"|\bagora\s+(?:no|na|em)\b",
    re.IGNORECASE,
)


def _declared_origin(tracker: Tracker) -> tuple[Text | None, Text | None]:
    """Origem declarada pelo utilizador: (nome_canónico, place_consumido).

    Distingue "fui para o piso 1" / "estou na Worten" (origem/localização) de
    "como vou ao piso 1" (destino). Suporta piso e loja. `place_consumido` é o
    valor da entidade place usada como origem, para o chamador não a tratar
    também como destino. Devolve (None, None) sem palavra de presença.
    """
    text = tracker.latest_message.get("text") or ""
    if not _PRESENCE_RE.search(text):
        return None, None
    floor = _norm_floor(next(tracker.get_latest_entity_values("floor"), None))
    if floor:
        return _floor_label(floor), None
    # Loja declarada: a localização passa a ser o piso dessa loja.
    for place in tracker.get_latest_entity_values("place"):
        key = next((k for k in M.STORES if k.lower() == place.lower()), None)
        if key:
            return _floor_label(M.STORES[key]["floor"]), place
    return None, None


def _floor_label(floor: Text | None) -> Text | None:
    """Etiqueta curta de um piso ('1' -> 'Piso 1')."""
    return f"Piso {floor}" if floor is not None else None


def _declared_floor_room(tracker: Tracker) -> Text | None:
    """Compatibilidade: apenas o nome da origem declarada (sem place consumido)."""
    name, _ = _declared_origin(tracker)
    return name


def _read_alerts() -> list[dict[str, Any]]:
    return _read_json(ALERTS_FILE, [])


def _write_alerts(alerts: list[dict[str, Any]]) -> None:
    _write_json(ALERTS_FILE, alerts)


def _new_id(alerts: list[dict[str, Any]]) -> Text:
    return f"a{int(time.time())}{len(alerts)}"


class ActionSetRoom(Action):
    """Muda a sala/zona atual (disparada pelos botões de navegação)."""

    def name(self) -> Text:
        return "action_set_room"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        room = next(tracker.get_latest_entity_values("room"), None)
        floor = _norm_floor(next(tracker.get_latest_entity_values("floor"), None))

        # Destino exato escolhido: fixa a sala atual
        if room:
            dispatcher.utter_message(
                text=f"Está agora em: *{room}*.",
                buttons=[
                    {"title": "O que há aqui?", "payload": "/faq_sala"},
                    {"title": "Mudar de novo", "payload": "/navegar"},
                ],
            )
            return [SlotSet("current_room", room)]

        # Piso indicado ("fui para o piso 1"): fixa a localização e oferece zonas
        if floor:
            label = _floor_label(floor)
            rooms = M.rooms_for_floor(floor)
            if label and rooms:
                buttons = [{"title": r, "payload": f'/navegar{{"room": "{r}"}}'} for r in rooms]
                dispatcher.utter_message(
                    text=f"Está agora em: *{label}*. Destinos neste piso:", buttons=buttons
                )
                return [SlotSet("current_room", label)]

        dispatcher.utter_message(response="utter_pedir_para_navegar")
        return []


class ActionListStores(Action):
    """Lista lojas filtradas por categoria e/ou piso (NLG dinâmica)."""

    def name(self) -> Text:
        return "action_list_stores"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        category = next(tracker.get_latest_entity_values("category"), None)
        floor = _norm_floor(next(tracker.get_latest_entity_values("floor"), None))

        stores = M.stores_by(category=category, floor=floor)
        if not stores:
            dispatcher.utter_message(
                text="Não encontrei lojas com esse critério. Quer ver todas as lojas?",
                buttons=[{"title": "Ver todas", "payload": "/listar_lojas"}],
            )
            return []

        filtro = []
        if category:
            filtro.append(f"categoria *{category}*")
        if floor:
            filtro.append(f"piso *{floor}*")
        cab = (" (" + ", ".join(filtro) + ")") if filtro else ""

        linhas = [f"• *{s}* - {M.STORES[s]['info']} (Piso {M.STORES[s]['floor']})" for s in stores]
        dispatcher.utter_message(text=f"Lojas{cab}:\n" + "\n".join(linhas))
        return []


class ActionStoreInfo(Action):
    """Q&A sobre uma loja específica."""

    def name(self) -> Text:
        return "action_store_info"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        place = next(tracker.get_latest_entity_values("place"), None) or tracker.get_slot("requested_place")
        if not place:
            dispatcher.utter_message(text="Que loja procura? Diga o nome (ex.: 'onde fica a Fnac?').")
            return []

        key = next((k for k in M.STORES if k.lower() == place.lower()), None)
        if not key:
            dispatcher.utter_message(
                text=f"Não tenho informação sobre '{place}'. Quer ver a lista de lojas?",
                buttons=[{"title": "Ver lojas", "payload": "/listar_lojas"}],
            )
            return []

        meta = M.STORES[key]
        buttons = [{"title": f"Como chego à {key}?", "payload": f'/pedir_direcoes{{"place": "{key}"}}'}]
        if M.catalog_for(key):
            buttons.append({"title": f"Comprar na {key}", "payload": f'/comprar{{"place": "{key}"}}'})
        dispatcher.utter_message(
            text=(
                f"*{key}*\n"
                f"• {meta['info']}\n"
                f"• Categoria: {meta['categoria']}\n"
                f"• Piso: {meta['floor']}\n"
                f"• Horário: {meta['horario']}"
            ),
            buttons=buttons,
        )
        return [SlotSet("requested_place", key)]


class ActionGuideToPlace(Action):
    """Dá direções para uma loja, facility ou piso, a partir da sala atual."""

    def name(self) -> Text:
        return "action_guide_to_place"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        events: list[EventType] = []
        origem = tracker.get_slot("current_room") or "Piso 0"
        facility = next(tracker.get_latest_entity_values("facility"), None)
        floor = _norm_floor(next(tracker.get_latest_entity_values("floor"), None))

        # "Estou no piso 1 / na Worten, como chego a X": é a ORIGEM, não o destino.
        declared, consumed = _declared_origin(tracker)
        if declared:
            origem = declared
            events.append(SlotSet("current_room", declared))
            floor = None  # consumido como origem

        # Destino = primeira loja indicada que não seja a origem declarada.
        place = next(
            (p for p in tracker.get_latest_entity_values("place")
             if not consumed or p.lower() != consumed.lower()),
            None,
        )
        # Só recorre ao destino memorizado se a mensagem atual não indicar outro
        # destino explícito (serviço/facility ou piso). Caso contrário a última
        # loja pedida sobreporia-se a "como chego à entrada?".
        if not place and not facility and not floor:
            place = tracker.get_slot("requested_place")

        if place:
            key = next((k for k in M.STORES if k.lower() == place.lower()), None)
            if key:
                destino_piso = M.STORES[key]["floor"]
                dispatcher.utter_message(
                    text=(
                        f"De *{origem}* para a *{key}* (Piso {destino_piso}):\n"
                        f"Siga até ao átrio central, use os elevadores/escadas rolantes até ao Piso {destino_piso} "
                        f"e a loja fica sinalizada nesse piso."
                    )
                )
                return events

        if facility:
            desc = M.FACILITIES.get(facility, None)
            if desc:
                dispatcher.utter_message(text=f"De *{origem}*: {desc}")
                return events

        # Destino "restauração / praça de alimentação / comer" (Piso 2)
        text = (tracker.latest_message.get("text") or "").lower()
        if any(k in text for k in ("restaura", "praça de aliment", "praca de aliment", "comer")):
            dispatcher.utter_message(
                text=(
                    f"De *{origem}* para a *Praça de Alimentação* (Piso 2):\n"
                    "Siga até ao átrio central e suba pelos elevadores/escadas rolantes até ao Piso 2."
                )
            )
            return events

        if floor:
            name, meta = M.floor_by_number(floor)
            if name:
                dispatcher.utter_message(
                    text=f"De *{origem}* para o *{_floor_label(floor)}*: use os elevadores centrais. {meta['descricao']}"
                )
                return events

        # Sem destino reconhecido. Se ao menos atualizámos a localização, confirma-o.
        if events:
            dispatcher.utter_message(text=f"Atualizei a sua localização para *{origem}*. Para onde quer ir?")
            return events

        dispatcher.utter_message(text="Para onde quer ir? Indique uma loja, piso ou serviço (ex.: casa de banho).")
        return events


class ActionFindFacility(Action):
    """Localiza um serviço/facility (wc, saídas, entradas, estacionamento...)."""

    def name(self) -> Text:
        return "action_find_facility"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        facility = next(tracker.get_latest_entity_values("facility"), None)
        if not facility:
            dispatcher.utter_message(
                text="Que serviço procura?",
                buttons=[
                    {"title": "Casa de banho", "payload": '/info_facility{"facility": "casa de banho"}'},
                    {"title": "Saída de emergência", "payload": '/info_facility{"facility": "saida_emergencia"}'},
                    {"title": "Estacionamento", "payload": '/info_facility{"facility": "estacionamento"}'},
                ],
            )
            return []

        desc = M.FACILITIES.get(facility)
        if not desc:
            desc = next((v for k, v in M.FACILITIES.items() if facility in k or k in facility), None)
        if not desc:
            dispatcher.utter_message(text=f"Não tenho indicação para '{facility}'.")
            return []

        dispatcher.utter_message(text=f"{desc}")
        return [SlotSet("facility", facility)]


class ActionRestaurants(Action):
    """Mostra a restauração e zonas para comer/sentar."""

    def name(self) -> Text:
        return "action_restaurants"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        # "Estou no piso 1, onde como?": atualiza a localização declarada.
        events: list[EventType] = []
        declared = _declared_floor_room(tracker)
        origem = declared or tracker.get_slot("current_room") or "Entrada Principal (Piso 0)"
        if declared:
            events.append(SlotSet("current_room", declared))

        food = next(tracker.get_latest_entity_values("food"), None)
        if food and food.lower() in M.FOOD_MAP:
            sugest = ", ".join(M.FOOD_MAP[food.lower()])
            dispatcher.utter_message(text=f"Para *{food}*, experimente: {sugest} (Praça de Alimentação, Piso 2).")
            return events

        rest = M.stores_by(category="restauracao")
        linhas = [f"• *{r}* - {M.STORES[r]['info']} ({M.STORES[r]['horario']})" for r in rest]
        mesas = "\n".join(f"• {z}" for z in M.SEATING)
        chegar = f"De *{origem}*: suba até ao Piso 2 pelos elevadores/escadas rolantes do átrio central.\n\n"
        dispatcher.utter_message(
            text=(
                chegar
                + "*Praça de Alimentação* (Piso 2):\n"
                + "\n".join(linhas)
                + "\n\nZonas com mesas:\n"
                + mesas
            )
        )
        return events


class ActionParking(Action):
    """Informação de estacionamento."""

    def name(self) -> Text:
        return "action_parking"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        meta = M.FLOORS["Piso -1 - Estacionamento"]
        zonas = ", ".join(meta["zonas"])
        dispatcher.utter_message(
            text=(
                f"*Estacionamento* (Piso -1): {meta['descricao']}\n"
                f"Zonas: {zonas}.\n2h grátis com compras. Carregadores EV na Zona C."
            ),
            buttons=[{"title": "Guia-me até lá", "payload": '/pedir_direcoes{"facility": "estacionamento"}'}],
        )
        return []


class ActionWhereAmI(Action):
    """Indica a sala/zona atual (estado do slot current_room)."""

    def name(self) -> Text:
        return "action_where_am_i"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        room = tracker.get_slot("current_room") or "Entrada Principal (Piso 0)"
        dispatcher.utter_message(
            text=f"Está em: *{room}*.",
            buttons=[
                {"title": "O que há aqui?", "payload": "/faq_sala"},
                {"title": "Mudar de zona", "payload": "/navegar"},
            ],
        )
        return []


class ActionRoomFaq(Action):
    """Q&A sobre a zona/piso atual (ou um piso indicado)."""

    def name(self) -> Text:
        return "action_room_faq"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        floor = _norm_floor(next(tracker.get_latest_entity_values("floor"), None))
        if floor:
            name, meta = M.floor_by_number(floor)
        else:
            room = tracker.get_slot("current_room") or "Piso 0 - Moda"
            name, meta = next(((n, m) for n, m in M.FLOORS.items() if n == room), (None, None))
            if not name:
                name, meta = M.floor_by_number(_norm_floor(room) or "0")

        if not name:
            dispatcher.utter_message(text="Não reconheci essa zona. Quer mudar de zona?",
                                     buttons=[{"title": "Mudar de zona", "payload": "/navegar"}])
            return []

        lojas = M.stores_by(floor=meta["floor"])
        zonas = ", ".join(meta["zonas"])
        txt = f"*{name}*\n{meta['descricao']}\nZonas: {zonas}."
        if lojas:
            txt += "\nLojas: " + ", ".join(lojas) + "."
        dispatcher.utter_message(text=txt)
        return []


class ActionShowAlerts(Action):
    """Mostra os avisos/alertas ativos do edifício (separador Alertas)."""

    def name(self) -> Text:
        return "action_show_alerts"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        alerts = _read_alerts()
        ativos = [a for a in alerts if a.get("active", True)]
        if not ativos:
            dispatcher.utter_message(text="Não há avisos ativos de momento.")
            return []

        for a in ativos:
            buttons = []
            if a.get("carplate"):
                buttons.append({"title": "É o meu carro - guiar",
                                "payload": f'/responder_chamada{{"carplate": "{a["carplate"]}"}}'})
            if a.get("target"):
                buttons.append({"title": f"Ir a {a['target']}", "payload": "/responder_chamada"})
            dispatcher.utter_message(text=f"*{a.get('tipo', 'Aviso')}*: {a.get('mensagem', '')}",
                                     buttons=buttons or None)
        return []


class ActionRespondToPaging(Action):
    """Trata a resposta a uma chamada/aviso e dá direções."""

    def name(self) -> Text:
        return "action_respond_to_paging"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        carplate = next(tracker.get_latest_entity_values("carplate"), None) or tracker.get_slot("carplate")
        alerts = _read_alerts()
        match = next((a for a in alerts if a.get("carplate") and a.get("carplate") == carplate), None)
        target = (match or {}).get("target", "Balcão de Informações (Piso 0)")

        origem = tracker.get_slot("current_room") or "Entrada Principal (Piso 0)"
        msg = f"A encaminhar para *{target}*.\nDe *{origem}*: use os elevadores centrais e siga a sinalética."
        if carplate:
            msg = f"Matrícula *{carplate}* confirmada. " + msg
        dispatcher.utter_message(text=msg)
        return [SlotSet("carplate", carplate), SlotSet("requested_place", target)]


class ActionAdminEvent(Action):
    """Eventos de Admin: publicam avisos no canal de Alertas.

    Disparada pela consola de Admin do front-end. Escreve em alerts.json,
    que os clientes leem via action_show_alerts.
    """

    # Só a consola de Admin pode operar. Em produção, usar auth real no canal
    ADMIN_SENDERS = {"admin-console"}

    def name(self) -> Text:
        return "action_admin_event"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        if tracker.sender_id not in self.ADMIN_SENDERS:
            dispatcher.utter_message(text="Operação reservada à consola de Admin.")
            return []
        intent = tracker.get_intent_of_latest_message()
        alerts = _read_alerts()

        if intent == "admin_limpar":
            _write_alerts([])
            dispatcher.utter_message(text="Canal de Alertas limpo (0 avisos ativos).")
            return []

        if intent == "admin_ocupacao":
            area = M.area_match(next(tracker.get_latest_entity_values("area"), None) or "")
            valor = next(tracker.get_latest_entity_values("pessoas"), None)
            m = re.search(r"\d+", str(valor or ""))
            if not area or not m:
                dispatcher.utter_message(text="Indique área e número de pessoas válidos.")
                return []
            occ = _read_json(OCC_FILE, {})
            occ[area] = int(m.group(0))
            _write_json(OCC_FILE, occ)
            dispatcher.utter_message(text=f"Ocupação de *{area}* definida para {occ[area]} pessoas.")
            return []

        if intent == "admin_agenda":
            dia = next(tracker.get_latest_entity_values("dia"), None) or "Sem dia"
            hora = next(tracker.get_latest_entity_values("hora"), None) or ""
            titulo = next(tracker.get_latest_entity_values("mensagem"), None) or "Evento"
            local = next(tracker.get_latest_entity_values("target"), None) or ""
            agenda = _read_json(AGENDA_FILE, [])
            agenda.append({"dia": dia, "hora": hora, "titulo": titulo, "local": local})
            _write_json(AGENDA_FILE, agenda)
            dispatcher.utter_message(text=f"Evento adicionado à agenda: {dia} {hora} - {titulo}.")
            return []

        novo: dict[str, Any] = {"id": _new_id(alerts), "active": True}

        if intent == "admin_perdido":
            mensagem = next(tracker.get_latest_entity_values("mensagem"), None) or "Item encontrado. Reclame no Balcão de Informações (Piso 0)."
            novo.update(tipo="Perdidos e Achados", mensagem=mensagem)
            alerts.append(novo)
            _write_alerts(alerts)
            dispatcher.utter_message(text=f"Publicado em Perdidos e Achados: {mensagem}")
            return []

        if intent == "admin_paging":
            carplate = next(tracker.get_latest_entity_values("carplate"), None) or "??-??-??"
            target = next(tracker.get_latest_entity_values("target"), None) or "Balcão de Informações (Piso 0)"
            novo.update(
                tipo="Chamada",
                mensagem=f"Solicita-se ao proprietário do veículo com a matrícula {carplate} que se dirija a {target}.",
                carplate=carplate,
                target=target,
            )
        elif intent == "admin_emergencia":
            novo.update(
                tipo="Emergência",
                mensagem="Simulação de evacuação. Dirija-se à saída de emergência mais próxima seguindo a sinalética verde e as instruções da segurança.",
                target="Saída de emergência",
            )
        else:
            mensagem = next(tracker.get_latest_entity_values("mensagem"), None) or "Aviso geral do Centro Comercial."
            novo.update(tipo="Aviso", mensagem=mensagem)

        alerts.append(novo)
        _write_alerts(alerts)
        dispatcher.utter_message(text=f"Evento publicado no canal de Alertas: {novo['mensagem']}")
        return []


def _panel_payload(cat: dict) -> dict[str, Any]:
    """Dados do painel lateral da loja."""
    return {
        "panel": {
            "loja": cat["loja"],
            "descricao": cat["descricao"],
            "imagem": cat.get("imagem", ""),
            "items": cat["items"],
        }
    }


class ValidateCompraForm(FormValidationAction):
    """Valida o formulário de compra (loja, artigo, quantidade) e abre o painel."""

    def name(self) -> Text:
        return "validate_compra_form"

    def validate_compra_loja(self, value, dispatcher, tracker, domain):
        cat = M.catalog_for(value)
        if not cat:
            lojas = ", ".join(M.stores_with_catalog())
            dispatcher.utter_message(text=f"Não vendo nessa loja. Lojas disponíveis: {lojas}.")
            return {"compra_loja": None}
        dispatcher.utter_message(json_message=_panel_payload(cat))
        dispatcher.utter_message(text=f"A iniciar compra na *{cat['loja']}*. Veja os artigos no painel ao lado.")
        return {"compra_loja": cat["loja"]}

    def validate_compra_item(self, value, dispatcher, tracker, domain):
        loja = tracker.get_slot("compra_loja")
        item = M.find_item(loja, value)
        if not item:
            cat = M.catalog_for(loja)
            nomes = ", ".join(i["nome"] for i in cat["items"]) if cat else ""
            dispatcher.utter_message(text=f"Esse artigo não está disponível. Artigos: {nomes}.")
            return {"compra_item": None}
        return {"compra_item": item["nome"]}

    def validate_compra_qty(self, value, dispatcher, tracker, domain):
        m = re.search(r"\d+", str(value))
        qty = int(m.group(0)) if m else 0
        if qty < 1:
            dispatcher.utter_message(text="Indique uma quantidade válida (ex.: 2).")
            return {"compra_qty": None}
        return {"compra_qty": str(qty)}


class ActionSubmitPurchase(Action):
    """Resumo final da compra (recap) e fecha o painel da loja."""

    def name(self) -> Text:
        return "action_submit_purchase"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain) -> list[EventType]:
        loja = tracker.get_slot("compra_loja")
        nome = tracker.get_slot("compra_item")
        qty = int(tracker.get_slot("compra_qty") or 1)
        item = M.find_item(loja, nome) or {"nome": nome, "preco": 0.0}
        total = qty * float(item["preco"])

        dispatcher.utter_message(
            text=(
                "*Resumo da compra*\n"
                f"• Loja: {loja}\n"
                f"• Artigo: {item['nome']}\n"
                f"• Quantidade: {qty}\n"
                f"• Preço unitário: {item['preco']:.2f} EUR\n"
                f"• Total: {total:.2f} EUR\n"
                "Compra simulada registada. Obrigado!"
            ),
            buttons=[
                {"title": "Comprar mais", "payload": f'/comprar{{"place": "{loja}"}}'},
                {"title": "Voltar ao assistente", "payload": "/onde_estou"},
            ],
        )
        dispatcher.utter_message(json_message={"panel": None})
        return [
            SlotSet("compra_loja", None),
            SlotSet("compra_item", None),
            SlotSet("compra_qty", None),
        ]


# Áreas com mesas, ocupação e reservas

def _areas_state() -> list[dict[str, Any]]:
    occ = _read_json(OCC_FILE, {})
    out = []
    for nome, cap in M.AREAS.items():
        ocupacao = int(occ.get(nome, 0))
        out.append({"nome": nome, "ocupacao": ocupacao, "capacidade": cap,
                    "livre": max(cap - ocupacao, 0)})
    return out


def _areas_panel() -> dict[str, Any]:
    return {"panel": {"tipo": "areas", "titulo": "Áreas de mesas", "areas": _areas_state()}}


class ActionListAreas(Action):
    """Lista as áreas de mesas com ocupação/lugares livres e abre o painel."""

    def name(self) -> Text:
        return "action_list_areas"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        areas = _areas_state()
        dispatcher.utter_message(json_message=_areas_panel())
        linhas = [f"• *{a['nome']}*: {a['ocupacao']}/{a['capacidade']} ({a['livre']} livres)" for a in areas]
        dispatcher.utter_message(
            text="Ocupação das áreas de mesas:\n" + "\n".join(linhas),
            buttons=[{"title": f"Reservar - {a['nome']}", "payload": f'/reservar{{"area": "{a["nome"]}"}}'} for a in areas],
        )
        return []


class ActionCheckin(Action):
    """Check-in numa área: o utilizador diz para onde vai e a ocupação sobe."""

    def name(self) -> Text:
        return "action_checkin"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        area = M.area_match(next(tracker.get_latest_entity_values("area"), None) or "")
        if not area:
            dispatcher.utter_message(text="Para que área se dirige? (ex.: Esplanada interior, Terraço)")
            return []
        occ = _read_json(OCC_FILE, {})
        occ[area] = int(occ.get(area, 0)) + 1
        _write_json(OCC_FILE, occ)
        cap = M.AREAS.get(area, 0)
        dispatcher.utter_message(
            text=f"Registado: vai para *{area}*. Ocupação atual: {occ[area]}/{cap}.",
            buttons=[{"title": "Ver áreas", "payload": "/ver_mesas"},
                     {"title": "Guia-me até lá", "payload": f'/navegar{{"room": "{area}"}}'}],
        )
        return [SlotSet("current_room", area)]


class ValidateReservaForm(FormValidationAction):
    """Valida a reserva de mesa (área e nº de pessoas)."""

    def name(self) -> Text:
        return "validate_reserva_form"

    def validate_reserva_area(self, value, dispatcher, tracker, domain):
        area = M.area_match(value)
        if not area:
            dispatcher.utter_message(text="Não reconheci essa área. Veja as opções no painel ao lado.")
            return {"reserva_area": None}
        dispatcher.utter_message(json_message=_areas_panel())
        return {"reserva_area": area}

    def validate_reserva_pessoas(self, value, dispatcher, tracker, domain):
        m = re.search(r"\d+", str(value))
        n = int(m.group(0)) if m else 0
        if n < 1:
            dispatcher.utter_message(text="Quantas pessoas? Indique um número (ex.: 4).")
            return {"reserva_pessoas": None}
        area = tracker.get_slot("reserva_area")
        livres = next((a["livre"] for a in _areas_state() if a["nome"] == area), 0)
        if n > livres:
            dispatcher.utter_message(text=f"Só há {livres} lugares livres em {area}. Indique um número menor ou escolha outra área.")
            return {"reserva_pessoas": None}
        return {"reserva_pessoas": str(n)}


class ActionSubmitReserva(Action):
    """Confirma a reserva, atualiza a ocupação e faz o resumo."""

    def name(self) -> Text:
        return "action_submit_reserva"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain) -> list[EventType]:
        area = tracker.get_slot("reserva_area")
        n = int(tracker.get_slot("reserva_pessoas") or 1)
        occ = _read_json(OCC_FILE, {})
        occ[area] = int(occ.get(area, 0)) + n
        _write_json(OCC_FILE, occ)
        cap = M.AREAS.get(area, 0)
        andar = _norm_floor(area)  # área tem o piso no nome, ex.: "(Piso 3)"
        guia = f'/pedir_direcoes{{"floor": "piso {andar}"}}' if andar else "/pedir_direcoes"
        dispatcher.utter_message(
            text=(
                "*Reserva confirmada*\n"
                f"• Área: {area}\n"
                f"• Pessoas: {n}\n"
                f"• Ocupação atual: {occ[area]}/{cap}\n"
                "Mesa reservada (simulação). Bom apetite!"
            ),
            buttons=[{"title": "Guia-me até lá", "payload": guia}],
        )
        dispatcher.utter_message(json_message={"panel": None})
        return [SlotSet("reserva_area", None), SlotSet("reserva_pessoas", None)]


# "Sinto-me com sorte", memória de contexto e agenda

class ActionFeelLucky(Action):
    """Sugere um sítio aleatório para experimentar."""

    def name(self) -> Text:
        return "action_feel_lucky"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        loja = random.choice(list(M.STORES.keys()))
        meta = M.STORES[loja]
        room = f"{loja} (Piso {meta['floor']})"
        buttons = [{"title": f"Guia-me até {loja}", "payload": f'/navegar{{"room": "{room}"}}'},
                   {"title": "Outra sugestão", "payload": "/sentir_sorte"}]
        if M.catalog_for(loja):
            buttons.insert(1, {"title": f"Comprar na {loja}", "payload": f'/comprar{{"place": "{loja}"}}'})
        dispatcher.utter_message(
            text=f"Sugestão de hoje: *{loja}* (Piso {meta['floor']}) - {meta['info']}",
            buttons=buttons,
        )
        return []


class ActionSaveParking(Action):
    """Memoriza onde o utilizador estacionou (zona e/ou matrícula)."""

    def name(self) -> Text:
        return "action_save_parking"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain) -> list[EventType]:
        zona = next(tracker.get_latest_entity_values("parking"), None)
        plate = next(tracker.get_latest_entity_values("carplate"), None) or tracker.get_slot("carplate")
        if not zona and not plate:
            dispatcher.utter_message(text="Em que zona estacionou? (ex.: Zona B). Pode indicar a matrícula também.")
            return []
        partes = []
        if zona:
            partes.append(f"zona *{zona}*")
        if plate:
            partes.append(f"matrícula *{plate}*")
        dispatcher.utter_message(text="Guardado: o seu carro está na " + " / ".join(partes) + " (Piso -1).")
        return [SlotSet("parking_spot", zona), SlotSet("carplate", plate)]


class ActionWhereParked(Action):
    """Recorda onde o utilizador estacionou."""

    def name(self) -> Text:
        return "action_where_parked"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        zona = tracker.get_slot("parking_spot")
        plate = tracker.get_slot("carplate")
        if not zona and not plate:
            dispatcher.utter_message(
                text="Ainda não me disse onde estacionou. Diga, por exemplo: 'estacionei na Zona B'.")
            return []
        detalhe = []
        if zona:
            detalhe.append(f"*{zona}*")
        if plate:
            detalhe.append(f"matrícula *{plate}*")
        dispatcher.utter_message(
            text="O seu carro está em " + " / ".join(detalhe) + " (Piso -1).",
            buttons=[{"title": "Guia-me ao estacionamento", "payload": '/pedir_direcoes{"facility": "estacionamento"}'}],
        )
        return []


class ActionAddDestino(Action):
    """Acrescenta um sítio à lista de destinos do utilizador (memória)."""

    def name(self) -> Text:
        return "action_add_destino"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain) -> list[EventType]:
        place = next(tracker.get_latest_entity_values("place"), None)
        area = M.area_match(next(tracker.get_latest_entity_values("area"), None) or "")
        alvo = place or area
        if not alvo:
            dispatcher.utter_message(text="A que sítio quer que o lembre? (ex.: 'lembra-me de ir à Fnac')")
            return []
        destinos = list(tracker.get_slot("destinos") or [])
        if alvo not in destinos:
            destinos.append(alvo)
        dispatcher.utter_message(
            text=f"Anotado. Vou lembrá-lo de ir a *{alvo}*. Tem {len(destinos)} destino(s) na lista.",
            buttons=[{"title": "Ver os meus destinos", "payload": "/meus_destinos"}],
        )
        return [SlotSet("destinos", destinos)]


class ActionListDestinos(Action):
    """Lista os destinos memorizados do utilizador."""

    def name(self) -> Text:
        return "action_list_destinos"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        destinos = list(tracker.get_slot("destinos") or [])
        if not destinos:
            dispatcher.utter_message(text="Ainda não tem destinos guardados. Diga 'lembra-me de ir à Fnac'.")
            return []
        linhas = "\n".join(f"• {d}" for d in destinos)
        buttons = [{"title": f"Ir a {d}", "payload": f'/pedir_direcoes{{"place": "{d}"}}'} for d in destinos[:4]]
        dispatcher.utter_message(text=f"Os seus destinos:\n{linhas}", buttons=buttons)
        return []


class ActionAgenda(Action):
    """Mostra a agenda semanal de eventos (definida pelo Admin)."""

    def name(self) -> Text:
        return "action_agenda"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        agenda = _read_json(AGENDA_FILE, [])
        dia = next(tracker.get_latest_entity_values("dia"), None)
        if dia:
            d = dia.lower()
            agenda = [e for e in agenda if e.get("dia", "").lower() == d]
        if not agenda:
            dispatcher.utter_message(text="Não há eventos agendados para esse período.")
            return []
        linhas = [f"• *{e.get('dia','')}* {e.get('hora','')} - {e.get('titulo','')} ({e.get('local','')})" for e in agenda]
        titulo = f"Agenda - {dia}" if dia else "Agenda da semana"
        dispatcher.utter_message(text=f"{titulo}:\n" + "\n".join(linhas))
        return []


class ActionDefaultFallback(Action):
    """Fallback do core (ação de baixa confiança)."""

    def name(self) -> Text:
        return "action_default_fallback"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain):
        dispatcher.utter_message(response="utter_default")
        return []
