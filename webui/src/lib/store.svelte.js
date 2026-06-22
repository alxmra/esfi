// Estado reativo (Svelte 5 runes) e camada de rede para o canal REST do Rasa

const RASA_BASE = import.meta.env.VITE_RASA_URL || "http://localhost:5005";
const RASA_REST = `${RASA_BASE}/webhooks/rest/webhook`;
const RASA_TRACKER = (sender) =>
  `${RASA_BASE}/conversations/${sender}/tracker?include_events=NONE`;

const STORE_KEY = "mall-user";
const POLL_MS = 4000;

function slugify(name) {
  return (
    name
      .toLowerCase()
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "") || "user"
  );
}

async function postMessage(sender, message) {
  const res = await fetch(RASA_REST, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sender, message }),
  });
  return res.json();
}

class ChatStore {
  user = $state(localStorage.getItem(STORE_KEY) || null);
  conversations = $state([]);
  activeId = $state(null);
  view = $state("chat");
  alerts = $state([]);
  adminOpen = $state(false);
  storePanel = $state(null);
  hint = $state("");

  #slug = "";
  #seq = 0;
  #tourCount = 0;
  #alertsSender = "";
  #adminSender = "";
  #poll = null;

  get active() {
    return this.conversations.find((c) => c.id === this.activeId) || null;
  }
  get firstTour() {
    return this.conversations.find((c) => c.kind === "tour") || null;
  }
  get alertCount() {
    return this.alerts.filter((m) => m.text).length;
  }

  msgCount(conv) {
    return conv.history.filter((m) => m.role !== "system").length;
  }

  start(name) {
    this.user = name.trim();
    this.#slug = slugify(this.user);
    localStorage.setItem(STORE_KEY, this.user);

    this.conversations = [];
    this.alerts = [];
    this.#seq = 0;
    this.#tourCount = 0;
    this.activeId = null;
    this.view = "chat";
    this.#alertsSender = `${this.#slug}-alertas`;
    this.#adminSender = "admin-console";

    const tour = this.#createTour();
    this.switchTo(tour.id);

    this.refreshAlerts();
    this.#startPolling();
  }

  reset() {
    this.#stopPolling();
    localStorage.removeItem(STORE_KEY);
    this.user = null;
    this.conversations = [];
    this.alerts = [];
    this.activeId = null;
    this.view = "chat";
    this.adminOpen = false;
    this.storePanel = null;
    this.hint = "";
  }

  setView(v) {
    this.view = v;
    if (v === "alertas") this.refreshAlerts();
  }
  toggleAdmin() {
    this.adminOpen = !this.adminOpen;
  }

  #createTour() {
    this.#tourCount += 1;
    const label = `Assistente ${this.#tourCount}`;
    const conv = {
      id: ++this.#seq,
      label,
      kind: "tour",
      sender: `${this.#slug}-tour-${this.#tourCount}`,
      history: [],
      greeted: false,
      lastRoom: null,
    };
    this.conversations.push(conv);
    return conv;
  }

  newConversation() {
    const conv = this.#createTour();
    this.view = "chat";
    this.switchTo(conv.id);
  }

  switchTo(id) {
    this.activeId = id;
    this.view = "chat";
    const conv = this.active;
    if (conv && !conv.greeted) {
      conv.greeted = true;
      this.#send(conv, "/saudar");
    }
  }

  submit(text) {
    const conv = this.active;
    if (!conv || !text.trim()) return;
    conv.history.push({ role: "user", text: text.trim(), buttons: null });
    this.#send(conv, text.trim());
  }

  onButton(b) {
    const conv = this.active;
    if (!conv) return;
    conv.history.push({ role: "user", text: b.title, buttons: null });
    this.#send(conv, b.payload || b.title);
  }

  // Encaminha pedido do canal de Alertas para conversa do Assistente
  onAlertButton(b) {
    const target = this.firstTour || this.#createTour();
    this.activeId = target.id;
    this.view = "chat";
    target.history.push({ role: "user", text: b.title, buttons: null });
    this.#send(target, b.payload || b.title);
  }

  // Consola de Admin: eventos que publicam avisos no canal de Alertas
  async #admin(payload, gotoAlerts = true) {
    try {
      const data = await postMessage(this.#adminSender, payload);
      this.hint = (data[0] && data[0].text) || "";
      this.refreshAlerts();
      if (gotoAlerts) this.setView("alertas");
    } catch (_) {
      this.hint = "Falha ao publicar evento de Admin.";
    }
  }
  adminPaging(carplate, target) {
    const p = JSON.stringify({ carplate: carplate || "", target: target || "" });
    this.#admin(`/admin_paging${p}`);
  }
  adminBroadcast(mensagem) {
    const p = JSON.stringify({ mensagem: mensagem || "" });
    this.#admin(`/admin_broadcast${p}`);
  }
  adminEmergencia() {
    this.#admin("/admin_emergencia");
  }
  adminClear() {
    this.#admin("/admin_limpar");
  }
  adminPerdido(mensagem) {
    const p = JSON.stringify({ mensagem: mensagem || "" });
    this.#admin(`/admin_perdido${p}`);
  }
  adminOcupacao(area, pessoas) {
    const p = JSON.stringify({ area: area || "", pessoas: pessoas || "" });
    this.#admin(`/admin_ocupacao${p}`, false);
  }
  adminAgenda(dia, hora, mensagem, target) {
    const p = JSON.stringify({ dia: dia || "", hora: hora || "", mensagem: mensagem || "", target: target || "" });
    this.#admin(`/admin_agenda${p}`, false);
  }

  // Escolha no painel lateral responde ao formulário ativo
  panelPick(valor) {
    this.submit(valor);
  }
  buyItem(nome) {
    this.submit(nome);
  }

  async #send(conv, message) {
    try {
      const data = await postMessage(conv.sender, message);
      for (const r of data) {
        if (r.custom && Object.prototype.hasOwnProperty.call(r.custom, "panel")) {
          this.storePanel = r.custom.panel;
        }
        if (r.text || (r.buttons && r.buttons.length)) {
          conv.history.push({ role: "bot", text: r.text || "", buttons: r.buttons || null });
        }
      }
      this.#refreshRoom(conv);
    } catch (e) {
      this.hint =
        "Sem ligação ao Rasa. Confirme que 'rasa run --enable-api --cors *' está ativo na porta 5005.";
    }
  }

  async #refreshRoom(conv) {
    try {
      const res = await fetch(RASA_TRACKER(conv.sender));
      const tracker = await res.json();
      const room = tracker?.slots?.current_room;
      if (!room) return;
      if (conv.lastRoom && room !== conv.lastRoom) {
        conv.history.push({ role: "system", text: `Mudou de zona: agora esta em ${room}.` });
      }
      conv.lastRoom = room;
    } catch (_) {
      /* silencioso */
    }
  }

  async refreshAlerts() {
    try {
      const data = await postMessage(this.#alertsSender, "/ver_alertas");
      this.alerts = data.map((r) => ({ text: r.text || "", buttons: r.buttons || null }));
    } catch (_) {
      /* silencioso */
    }
  }

  #startPolling() {
    this.#stopPolling();
    this.#poll = setInterval(() => this.refreshAlerts(), POLL_MS);
  }
  #stopPolling() {
    if (this.#poll) clearInterval(this.#poll);
    this.#poll = null;
  }
}

export const store = new ChatStore();
