document.addEventListener("DOMContentLoaded", () => {
    // 1. Stílusok hozzáadása
    const style = document.createElement("style");
    style.textContent = `
    #chat-toggle {
      position: fixed; bottom: 24px; right: 24px;
      background: #38bdf8; color: #0f172a; border: none;
      padding: 12px 18px; border-radius: 999px; font-weight: 600;
      cursor: pointer; box-shadow: 0 8px 20px rgba(0,0,0,0.4); z-index: 1000;
    }
    #chat-box {
      position: fixed; bottom: 80px; right: 24px; width: 360px; height: 480px;
      background: #1e293b; border: 1px solid #334155; border-radius: 12px;
      display: none; flex-direction: column; overflow: hidden;
      box-shadow: 0 12px 30px rgba(0,0,0,0.5); z-index: 1000;
    }
    #chat-header {
      background: #0f172a; padding: 12px 16px; font-weight: 600; color: #f8fafc;
      border-bottom: 1px solid #334155; display: flex; justify-content: space-between;
    }
    #chat-messages {
      flex: 1; padding: 12px; overflow-y: auto; display: flex;
      flex-direction: column; gap: 8px; font-size: 0.9rem;
    }
    .msg { padding: 8px 12px; border-radius: 8px; max-width: 85%; line-height: 1.4; }
    .msg.user { background: #38bdf8; color: #0f172a; align-self: flex-end; }
    .msg.bot { background: #334155; color: #f8fafc; align-self: flex-start; }
    #chat-form { display: flex; border-top: 1px solid #334155; }
    #chat-input {
      flex: 1; background: #0f172a; color: #f8fafc; border: none;
      padding: 12px; outline: none;
    }
    #chat-send {
      background: #38bdf8; color: #0f172a; border: none;
      padding: 0 16px; font-weight: 600; cursor: pointer;
    }
  `;
    document.head.appendChild(style);

    // 2. HTML elemek létrehozása
    const container = document.createElement("div");
    container.innerHTML = `
    <button id="chat-toggle">💬 BI Asszisztens</button>
    <div id="chat-box">
      <div id="chat-header">
        <span>S&amp;P 500 AI Asszisztens</span>
        <span style="cursor:pointer" id="chat-close">✕</span>
      </div>
      <div id="chat-messages">
        <div class="msg bot">Szia! Kérdezz bátran a követett részvényekről, előrejelzésekről vagy szentimentekről.</div>
      </div>
      <form id="chat-form">
        <input id="chat-input" type="text" placeholder="Pl.: Mi a helyzet az MMM-mel?" required />
        <button id="chat-send" type="submit">Küld</button>
      </form>
    </div>
  `;
    document.body.appendChild(container);

    // 3. Eseménykezelés
    const chatToggle = document.getElementById("chat-toggle");
    const chatBox = document.getElementById("chat-box");
    const chatClose = document.getElementById("chat-close");
    const chatForm = document.getElementById("chat-form");
    const chatInput = document.getElementById("chat-input");
    const chatMessages = document.getElementById("chat-messages");

    chatToggle.onclick = () => {
        chatBox.style.display = chatBox.style.display === "flex" ? "none" : "flex";
    };
    chatClose.onclick = () => {
        chatBox.style.display = "none";
    };

    function addMessage(text, sender) {
        const div = document.createElement("div");
        div.className = `msg ${sender}`;
        div.textContent = text;
        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    chatForm.onsubmit = async (e) => {
        e.preventDefault();
        const text = chatInput.value.trim();
        if (!text) return;

        addMessage(text, "user");
        chatInput.value = "";

        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text })
            });
            const data = await res.json();
            addMessage(data.reply || data.error || "Nem érkezett válasz.", "bot");
        } catch (err) {
            addMessage("Hiba a szerver elérésekor.", "bot");
        }
    };
});