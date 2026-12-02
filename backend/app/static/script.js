const API = "";

let currentConversationId = null;
let isSending = false;

const elements = {
    messages: document.getElementById("messages"),
    welcome: document.getElementById("welcome-screen"),
    input: document.getElementById("message-input"),
    send: document.getElementById("send-btn"),
    conversations: document.getElementById("conversation-list"),
    documents: document.getElementById("document-list"),
    documentCount: document.getElementById("document-count"),
    pdfInput: document.getElementById("pdf-input"),
    modal: document.getElementById("settings-modal"),
    form: document.getElementById("llm-form"),
    toast: document.getElementById("toast")
};


async function apiRequest(path, options = {}) {
    const response = await fetch(`${API}${path}`, options);
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        const detail = data.detail;
        const message = typeof detail === "string"
            ? detail
            : detail
                ? JSON.stringify(detail)
                : `Error HTTP ${response.status}`;

        throw new Error(message);
    }

    return data;
}


function showToast(message) {
    elements.toast.textContent = message;
    elements.toast.classList.add("show");

    setTimeout(() => {
        elements.toast.classList.remove("show");
    }, 3000);
}


function renderMessage(role, content, citations = []) {
    elements.welcome.style.display = "none";

    const message = document.createElement("div");
    message.className = `message ${role}`;

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = role === "user" ? "TÚ" : "AI";

    const body = document.createElement("div");
    body.className = "message-content";
    body.textContent = content;

    if (role === "assistant" && citations.length > 0) {
        const citationBox = document.createElement("div");
        citationBox.className = "citations";

        const title = document.createElement("strong");
        title.textContent = "Fuentes consultadas";

        citationBox.appendChild(title);

        citations.forEach(citation => {
            const item = document.createElement("div");
            item.textContent = `${citation.filename || "Documento"} · Fragmento ${citation.chunk_id ?? ""}`;
            citationBox.appendChild(item);
        });

        body.appendChild(citationBox);
    }

    message.appendChild(avatar);
    message.appendChild(body);

    elements.messages.appendChild(message);
    elements.messages.scrollTop = elements.messages.scrollHeight;
}


async function loadConversations() {
    try {
        const conversations = await apiRequest("/chat/conversations");

        elements.conversations.innerHTML = "";

        if (!conversations.length) {
            elements.conversations.innerHTML =
                '<p class="empty-state">No hay conversaciones todavía.</p>';
            return;
        }

        conversations.forEach(conversation => {
            const item = document.createElement("div");
            item.className = "conversation-item";
            item.textContent = conversation.title || "Nueva conversación";
            item.title = item.textContent;

            if (conversation.id === currentConversationId) {
                item.classList.add("active");
            }

            item.addEventListener("click", () => {
                loadConversation(conversation.id);
            });

            elements.conversations.appendChild(item);
        });

    } catch (error) {
        showToast(`Error al cargar conversaciones: ${error.message}`);
    }
}


async function loadConversation(conversationId) {
    try {
        const data = await apiRequest(
            `/chat/conversations/${conversationId}/history`
        );

        currentConversationId = conversationId;
        elements.messages.innerHTML = "";
        elements.welcome.style.display = "none";

        if (!data.messages.length) {
            elements.welcome.style.display = "block";
        }

        data.messages.forEach(message => {
            renderMessage(
                message.role,
                message.content,
                message.citations || []
            );
        });

        await loadConversations();

    } catch (error) {
        showToast(`Error al abrir conversación: ${error.message}`);
    }
}


async function createConversation() {
    try {
        const data = await apiRequest("/chat/conversations", {
            method: "POST"
        });

        currentConversationId = data.id;
        elements.messages.innerHTML = "";
        elements.welcome.style.display = "block";

        await loadConversations();

    } catch (error) {
        showToast(`Error al crear conversación: ${error.message}`);
    }
}


async function sendMessage() {
    const message = elements.input.value.trim();

    if (!message || isSending) return;

    isSending = true;
    elements.input.value = "";
    elements.input.style.height = "auto";
    elements.send.disabled = true;

    renderMessage("user", message);

    const loading = document.createElement("div");
    loading.className = "message assistant";

    const loadingAvatar = document.createElement("div");
    loadingAvatar.className = "message-avatar";
    loadingAvatar.textContent = "AI";

    const loadingContent = document.createElement("div");
    loadingContent.className = "message-content";
    loadingContent.textContent = "Consultando documentos...";

    loading.appendChild(loadingAvatar);
    loading.appendChild(loadingContent);

    elements.messages.appendChild(loading);
    elements.messages.scrollTop = elements.messages.scrollHeight;

    try {
        const data = await apiRequest("/chat/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message,
                conversation_id: currentConversationId,
                top_k: 5
            })
        });

        loading.remove();

        currentConversationId = data.conversation_id;

        renderMessage(
            "assistant",
            data.message,
            data.citations || []
        );

        await loadConversations();

    } catch (error) {
        loading.remove();

        renderMessage(
            "assistant",
            `No fue posible procesar tu pregunta: ${error.message}`
        );

    } finally {
        isSending = false;
        elements.send.disabled = false;
        elements.input.focus();
    }
}


async function loadDocuments() {
    try {
        const documents = await apiRequest("/documents/");

        elements.documents.innerHTML = "";
        elements.documentCount.textContent = documents.length;

        if (!documents.length) {
            elements.documents.innerHTML =
                '<p class="empty-state">No hay documentos cargados.</p>';
            return;
        }

        documents.forEach(document => {
            const item = document.createElement("div");
            item.className = "document-item";

            const icon = document.createElement("div");
            icon.className = "document-icon";
            icon.textContent = "PDF";

            const details = document.createElement("div");
            details.className = "document-details";

            const name = document.createElement("strong");
            name.textContent = document.filename;

            const status = document.createElement("span");
            status.textContent = document.status;

            details.appendChild(name);
            details.appendChild(status);

            item.appendChild(icon);
            item.appendChild(details);

            elements.documents.appendChild(item);
        });

    } catch (error) {
        showToast(`Error al cargar documentos: ${error.message}`);
    }
}


async function uploadDocument(file) {
    if (!file) return;

    if (
        file.type !== "application/pdf" &&
        !file.name.toLowerCase().endsWith(".pdf")
    ) {
        showToast("Selecciona un archivo PDF.");
        elements.pdfInput.value = "";
        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    elements.pdfInput.disabled = true;

    try {
        showToast("Subiendo documento...");

        const uploadedDocument = await apiRequest("/documents/upload", {
            method: "POST",
            body: formData
        });

        if (!uploadedDocument.id) {
            throw new Error(
                "El servidor no devolvió el identificador del documento."
            );
        }

        const documentId = uploadedDocument.id;

        showToast("PDF cargado. Extrayendo texto...");

        await apiRequest(`/documents/${documentId}/process`, {
            method: "POST"
        });

        showToast("Texto extraído. Generando embeddings...");

        const embeddingResult = await apiRequest(
            `/documents/${documentId}/embed`,
            {
                method: "POST"
            }
        );

        showToast(
            `Documento procesado. ${embeddingResult.total_chunks} fragmentos indexados.`
        );

    } catch (error) {
        showToast(`Error al procesar PDF: ${error.message}`);

    } finally {
        elements.pdfInput.disabled = false;
        elements.pdfInput.value = "";

        await loadDocuments();
    }
}


async function loadLLMConfig() {
    try {
        const config = await apiRequest("/llm/config");

        document.getElementById("llm-model").textContent = config.model;
        document.getElementById("llm-provider").textContent = config.provider;

        const status = document.getElementById("llm-status");
        status.textContent = "Activo";
        status.classList.add("active");

        document.getElementById("provider").value = config.provider;
        document.getElementById("base-url").value = config.base_url || "";
        document.getElementById("model").value = config.model;

    } catch (error) {
        document.getElementById("llm-model").textContent =
            "Ningún modelo activo";

        document.getElementById("llm-provider").textContent =
            "Configura un proveedor";

        const status = document.getElementById("llm-status");
        status.textContent = "Sin configurar";
        status.classList.remove("active");
    }
}


async function saveLLMConfig(event) {
    event.preventDefault();

    const config = {
        provider: document.getElementById("provider").value,
        base_url: document.getElementById("base-url").value.trim() || null,
        model: document.getElementById("model").value.trim(),
        api_key: document.getElementById("api-key").value.trim() || null
    };

    try {
        await apiRequest("/llm/config", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(config)
        });

        showToast("Configuración guardada correctamente.");

        elements.modal.classList.remove("open");

        document.getElementById("api-key").value = "";

        await loadLLMConfig();

    } catch (error) {
        showToast(`Error al guardar configuración: ${error.message}`);
    }
}


function openSettings() {
    elements.modal.classList.add("open");
}


function closeModal(modalId) {
    document.getElementById(modalId).classList.remove("open");
}


elements.send.addEventListener("click", sendMessage);

elements.input.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
});


elements.input.addEventListener("input", () => {
    elements.input.style.height = "auto";
    elements.input.style.height = `${elements.input.scrollHeight}px`;
});


document.getElementById("new-chat-btn").addEventListener(
    "click",
    createConversation
);


document.getElementById("settings-btn").addEventListener(
    "click",
    openSettings
);


document.getElementById("configure-llm-btn").addEventListener(
    "click",
    openSettings
);


document.querySelectorAll("[data-close]").forEach(button => {
    button.addEventListener("click", () => {
        closeModal(button.dataset.close);
    });
});


elements.modal.addEventListener("click", event => {
    if (event.target === elements.modal) {
        elements.modal.classList.remove("open");
    }
});


elements.form.addEventListener("submit", saveLLMConfig);


elements.pdfInput.addEventListener("change", event => {
    uploadDocument(event.target.files[0]);
});


document.querySelectorAll(".suggestion").forEach(button => {
    button.addEventListener("click", () => {
        elements.input.value = button.dataset.message;
        sendMessage();
    });
});


async function initializeApp() {
    await Promise.all([
        loadConversations(),
        loadDocuments(),
        loadLLMConfig()
    ]);
}


initializeApp();