"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const el = {
    conn: $("conn"), connText: $("conn-text"), state: $("state"), btn: $("activate"),
    transcript: $("transcript"), response: $("response"), error: $("error"),
  };
  const LABELS = {
    AGUARDANDO: ["Aguardando", "Ativar JARVIS", true],
    OUVINDO: ["Ouvindo", "Parar e enviar", true],
    PENSANDO: ["Pensando…", "Pensando…", false],
    FALANDO: ["Falando…", "Interromper voz", true],
    DESCONECTADO: ["Desconectado", "Desconectado", false],
  };
  const EMPTY_T = "Aguardando sua fala.";
  const EMPTY_R = "Sem resposta ainda.";

  let ws = null, state = "DESCONECTADO", retry = 0, timer = null, sent = false;

  function setText(node, text, emptyText) {
    node.textContent = text || emptyText;
    node.classList.toggle("empty", !text);
  }
  function clearError() { el.error.hidden = true; el.error.textContent = ""; }
  function showError(msg) { el.error.textContent = msg; el.error.hidden = false; }

  function setState(s) {
    if (!LABELS[s]) return;
    const prev = state;
    state = s;
    sent = false;
    const [stateText, btnText, enabled] = LABELS[s];
    document.body.dataset.state = s;
    el.state.textContent = stateText;
    el.btn.textContent = btnText;
    el.btn.disabled = !enabled;
    $("clear").disabled = s !== "AGUARDANDO";
    if (s === "OUVINDO" && prev !== "OUVINDO") {
      setText(el.transcript, "", EMPTY_T);
      setText(el.response, "", EMPTY_R);
      clearError();
    }
  }

  function setConn(kind, text) {
    el.conn.className = "conn " + kind;
    el.connText.textContent = text;
  }

  function connect() {
    clearTimeout(timer);
    setConn("", "Conectando…");
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    try { ws = new WebSocket(`${proto}//${location.host}/ws`); }
    catch { scheduleReconnect(); return; }
    const mine = ws;
    mine.onopen = () => { retry = 0; setConn("on", "Conectado"); };
    mine.onmessage = (ev) => {
      let m;
      try { m = JSON.parse(ev.data); } catch { return; }
      if (!m || typeof m !== "object") return;
      switch (m.type) {
        case "health":
          $("health").textContent = Object.entries(m.components).map(([k,v]) => k + " · " + v).join("   /   ");
          break;
        case "reset":
          setText(el.transcript, "", EMPTY_T);
          setText(el.response, "", EMPTY_R);
          clearError();
          break;
        case "state": setState(m.state); break;
        case "transcript": setText(el.transcript, String(m.text ?? ""), EMPTY_T); break;
        case "partial":
        case "response": setText(el.response, String(m.text ?? ""), EMPTY_R); break;
        case "error": showError(String(m.message || "Ocorreu um erro.")); break;
      }
    };
    mine.onclose = () => {
      if (mine !== ws) return;
      setState("DESCONECTADO");
      scheduleReconnect();
    };
    mine.onerror = () => { try { mine.close(); } catch {} };
  }

  function scheduleReconnect() {
    const delay = Math.min(10000, 500 * 2 ** retry++);
    setConn("off", `Desconectado. Reconectando em ${Math.ceil(delay / 1000)}s…`);
    clearTimeout(timer);
    timer = setTimeout(connect, delay);
  }

  $("clear").addEventListener("click", () => {
    if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify({type: "clear"}));
  });
  el.btn.addEventListener("click", () => {
    if (sent || el.btn.disabled || !ws || ws.readyState !== WebSocket.OPEN) return;
    if (state === "FALANDO") {
      ws.send(JSON.stringify({type: "interrupt"}));
      return;
    }
    if (state !== "AGUARDANDO" && state !== "OUVINDO") return;
    sent = true; // evita duplo clique; destravado na próxima mudança de estado
    ws.send(JSON.stringify({ type: "activate" }));
    setTimeout(() => { sent = false; }, 1500); // proteção caso o servidor ignore
  });

  setState("DESCONECTADO");
  connect();
})();
