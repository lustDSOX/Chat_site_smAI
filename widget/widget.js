(function () {
  // ─── Конфиг (берётся из атрибута data-api тега <script>) ───
  const scriptTag = document.currentScript;
  const API_URL = scriptTag?.dataset?.api || "http://localhost:8000";
  const SESSION_ID = "session_" + Math.random().toString(36).slice(2);

  // ─── Shadow DOM ─────────────────────────────────────────────
  const host = document.createElement("div");
  document.body.appendChild(host);
  const shadow = host.attachShadow({ mode: "open" });

  // ─── Стили ──────────────────────────────────────────────────
  const style = document.createElement("style");
  style.textContent = `
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: sans-serif; }

    /* Кнопка-пузырь */
    #bubble {
      position: fixed; bottom: 24px; right: 24px; z-index: 9999;
      width: 56px; height: 56px; border-radius: 50%;
      background: #2563eb; color: white; border: none;
      font-size: 26px; cursor: pointer;
      box-shadow: 0 4px 16px rgba(0,0,0,0.25);
      display: flex; align-items: center; justify-content: center;
      transition: background 0.2s;
    }
    #bubble:hover { background: #1d4ed8; }

    /* Окно чата */
    #chat-window {
      position: fixed; bottom: 92px; right: 24px; z-index: 9999;
      width: 360px; max-height: 520px;
      background: white; border-radius: 16px;
      box-shadow: 0 8px 32px rgba(0,0,0,0.18);
      display: flex; flex-direction: column;
      overflow: hidden;
      transition: opacity 0.2s, transform 0.2s;
    }
    #chat-window.hidden { opacity: 0; pointer-events: none; transform: translateY(16px); }

    /* Шапка */
    #chat-header {
      background: #2563eb; color: white;
      padding: 14px 16px;
      font-weight: 600; font-size: 15px;
      display: flex; align-items: center; gap: 8px;
    }
    #chat-header span { font-size: 20px; }

    /* Сообщения */
    #messages {
      flex: 1; overflow-y: auto;
      padding: 16px; display: flex; flex-direction: column; gap: 8px;
    }
    .msg {
      max-width: 80%; padding: 9px 13px;
      border-radius: 12px; font-size: 14px; line-height: 1.4;
    }
    .msg.bot {
      background: #f1f5f9; color: #1e293b;
      align-self: flex-start; border-bottom-left-radius: 4px;
    }
    .msg.user {
      background: #2563eb; color: white;
      align-self: flex-end; border-bottom-right-radius: 4px;
    }
    .msg a { color: #2563eb; }
    .msg.bot a { color: #2563eb; }
    .msg.user a { color: white; }

    /* Быстрые кнопки */
    #buttons-area {
      padding: 4px 16px 8px;
      display: flex; flex-wrap: wrap; gap: 6px;
    }
    .quick-btn {
      background: #eff6ff; color: #2563eb;
      border: 1px solid #bfdbfe; border-radius: 20px;
      padding: 5px 12px; font-size: 13px; cursor: pointer;
      transition: background 0.15s;
    }
    .quick-btn:hover { background: #dbeafe; }

    /* Поле ввода */
    #input-area {
      display: flex; gap: 8px;
      padding: 10px 12px; border-top: 1px solid #e2e8f0;
    }
    #user-input {
      flex: 1; border: 1px solid #cbd5e1; border-radius: 8px;
      padding: 8px 12px; font-size: 14px; outline: none;
    }
    #user-input:focus { border-color: #2563eb; }
    #send-btn {
      background: #2563eb; color: white; border: none;
      border-radius: 8px; padding: 8px 14px;
      cursor: pointer; font-size: 18px;
    }
    #send-btn:hover { background: #1d4ed8; }

    /* Мобилка */
    @media (max-width: 420px) {
      #chat-window { width: calc(100vw - 16px); right: 8px; bottom: 80px; }
    }
  `;
  shadow.appendChild(style);

  // ─── HTML ────────────────────────────────────────────────────
  const ui = document.createElement("div");
  ui.innerHTML = `
    <button id="bubble" title="Открыть чат">🐾</button>

    <div id="chat-window" class="hidden">
      <div id="chat-header">
        <span>🐾</span> MayDog — помощник
      </div>
      <div id="messages"></div>
      <div id="buttons-area"></div>
      <div id="input-area">
        <input id="user-input" type="text" placeholder="Напишите сообщение..." />
        <button id="send-btn">➤</button>
      </div>
    </div>
  `;
  shadow.appendChild(ui);

  // ─── Элементы ────────────────────────────────────────────────
  const bubble     = shadow.getElementById("bubble");
  const chatWindow = shadow.getElementById("chat-window");
  const messages   = shadow.getElementById("messages");
  const buttonsArea = shadow.getElementById("buttons-area");
  const userInput  = shadow.getElementById("user-input");
  const sendBtn    = shadow.getElementById("send-btn");

  // ─── Открыть / закрыть ───────────────────────────────────────
  let isOpen = false;
  bubble.addEventListener("click", () => {
    isOpen = !isOpen;
    chatWindow.classList.toggle("hidden", !isOpen);
    bubble.textContent = isOpen ? "✕" : "🐾";
    if (isOpen && messages.children.length === 0) {
      sendToApi("__init__");   // первое приветствие
    }
  });

  // ─── Отображение сообщений ───────────────────────────────────
  function addMessage(text, from = "bot") {
    const div = document.createElement("div");
    div.className = `msg ${from}`;
    // Простая замена ссылок на кликабельные
    div.innerHTML = text.replace(/(https?:\/\/[^\s]+)/g, '<a href="$1" target="_blank">$1</a>');
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;  // авто-скролл
  }

  // ─── Быстрые кнопки ──────────────────────────────────────────
  function renderButtons(btns) {
    buttonsArea.innerHTML = "";
    btns.forEach(label => {
      const btn = document.createElement("button");
      btn.className = "quick-btn";
      btn.textContent = label;
      btn.addEventListener("click", () => {
        addMessage(label, "user");
        renderButtons([]);
        sendToApi(label);
      });
      buttonsArea.appendChild(btn);
    });
  }

  // ─── Запрос к API ────────────────────────────────────────────
  async function sendToApi(message) {
    // Показываем индикатор загрузки
    const loader = document.createElement("div");
    loader.className = "msg bot";
    loader.textContent = "...";
    messages.appendChild(loader);
    messages.scrollTop = messages.scrollHeight;

    try {
      const res = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, session_id: SESSION_ID }),
      });
      const data = await res.json();
      loader.remove();
      addMessage(data.reply, "bot");
      renderButtons(data.buttons || []);
    } catch (e) {
      loader.remove();
      addMessage("Ошибка соединения. Попробуйте позже 😔", "bot");
    }
  }

  // ─── Отправка сообщения ──────────────────────────────────────
  function handleSend() {
    const text = userInput.value.trim();
    if (!text) return;
    addMessage(text, "user");
    renderButtons([]);
    userInput.value = "";
    sendToApi(text);
  }

  sendBtn.addEventListener("click", handleSend);
  userInput.addEventListener("keydown", e => {
    if (e.key === "Enter") handleSend();
  });
})();
