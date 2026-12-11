document.addEventListener("DOMContentLoaded", () => {
    // ==========================================
    // CHAT — connected to the RAG service via Flask (/api/chat)
    // ==========================================
    const chatForm = document.getElementById("chat-form");
    const chatInput = document.getElementById("chat-input");
    const sendButton = document.getElementById("send-message");
    const chatMessages = document.getElementById("chat-messages");
    const clearChatButton = document.getElementById("clear-chat");

    const GREETING =
        "Hello! I'm your Drug Safety Intelligence Assistant. You can ask me about active ingredients, adverse effects, and safety signal concepts. How can I help?";

    let isSending = false;
    let chatSession = 0; // increases on "clear" so late replies from an old chat are ignored

    function addMessage(text, sender) {
        const message = document.createElement("div");
        message.className = sender === "user" ? "message user-message" : "message assistant-message";

        const avatar = document.createElement("div");
        avatar.className = "message-avatar";
        const icon = document.createElement("i");
        icon.className = sender === "user" ? "bi bi-person-fill" : "bi bi-robot";
        avatar.appendChild(icon);

        const content = document.createElement("div");
        content.className = "message-content";

        const author = document.createElement("span");
        author.className = "message-author";
        author.textContent = sender === "user" ? "You" : "Curelytics AI";

        const bubble = document.createElement("div");
        bubble.className = "message-bubble";
        bubble.style.whiteSpace = "pre-wrap"; // keeps the line breaks of long RAG answers
        bubble.textContent = text;             // textContent only: the answer comes from an external service

        const time = document.createElement("span");
        time.className = "message-time";
        time.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

        content.append(author, bubble, time);
        message.append(avatar, content);
        chatMessages.appendChild(message);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        return bubble;
    }

    function setSending(state) {
        isSending = state;
        if (chatInput) chatInput.disabled = state;
        if (sendButton) sendButton.disabled = state;
        document.querySelectorAll(".prompt-btn").forEach(btn => { btn.disabled = state; });
    }

    async function sendMessage(value) {
        const text = (value || "").trim();
        if (!text || isSending) return;

        const session = chatSession;

        addMessage(text, "user");
        chatInput.value = "";
        setSending(true);

        const pending = addMessage("Searching the knowledge base… this can take up to a minute.", "assistant");

        try {
            const result = await CurelyticsAPI.ask(text);
            if (session !== chatSession) return; // chat was cleared while waiting

            const answer = result && typeof result.answer === "string" ? result.answer.trim() : "";
            pending.textContent = answer || "I couldn't find an answer for that question. Please try rephrasing it.";
        } catch (error) {
            if (session !== chatSession) return;
            pending.textContent = "Sorry, I couldn't get an answer right now. Please try again in a moment.";
            console.error("RAG request failed:", error);
        } finally {
            if (session === chatSession) {
                setSending(false);
                chatInput.focus();
            }
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }
    }

    chatForm?.addEventListener("submit", event => {
        event.preventDefault();
        sendMessage(chatInput.value);
    });

    document.querySelectorAll(".prompt-btn").forEach(btn =>
        btn.addEventListener("click", () => sendMessage(btn.dataset.prompt || ""))
    );

    clearChatButton?.addEventListener("click", () => {
        chatSession += 1;
        setSending(false);
        chatMessages.innerHTML = "";
        addMessage(GREETING, "assistant");
    });

    // ==========================================
    // ML ANALYSIS — unchanged
    // ==========================================
    const select = document.getElementById("analysis-ingredient");
    const button = document.getElementById("analyze-button");
    const resultBox = document.getElementById("analysis-result");
    const empty = document.getElementById("analysis-empty");

    CurelyticsAPI.searchIngredients().then(items => {
        if (!select) return;
        select.innerHTML =
            '<option value="">Choose ingredient</option>' +
            items.map(item => `<option value="${escapeHtml(item.name)}">${escapeHtml(item.name)}</option>`).join("");
    }).catch(() => {});

    button?.addEventListener("click", async () => {
        const ingredient = select.value;
        if (!ingredient) return select.focus();

        button.disabled = true;
        button.textContent = "Loading model output...";

        try {
            const prediction = await CurelyticsAPI.latestPrediction(ingredient);
            empty?.classList.add("d-none");
            resultBox?.classList.remove("d-none");
            document.getElementById("signal-score").textContent = `${prediction.score}/100`;
            document.getElementById("risk-category").textContent = prediction.risk_category;
            document.getElementById("analysis-description").textContent =
                `${prediction.explanation || "No explanation supplied."} Model: ${prediction.model_name} (${prediction.model_version}). This is a model output, not a diagnosis or proof of causation.`;
            document.getElementById("score-progress-bar").style.width = `${prediction.score}%`;
        } catch (error) {
            resultBox?.classList.add("d-none");
            empty?.classList.remove("d-none");
            const message = empty?.querySelector("p");
            if (message) {
                message.textContent = error.status === 404
                    ? "No illustrative demo analysis is available for this ingredient."
                    : "Could not load the local demo analysis. Please try again.";
            }
        } finally {
            button.disabled = false;
            button.innerHTML = '<i class="bi bi-stars"></i> Analyze Ingredient';
        }
    });

    function escapeHtml(value) {
        return String(value).replace(/[&<>"']/g, c => ({
            "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
        }[c]));
    }
});