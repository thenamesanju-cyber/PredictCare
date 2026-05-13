const chatbotToggler = document.querySelector(".chatbot-toggler");
const closeBtn = document.querySelector(".close-btn");
const chatbox = document.querySelector(".chatbox");
const chatInput = document.querySelector(".chat-input textarea");
const sendChatBtn = document.querySelector(".chat-input span");

let userMessage = null; // Variable to store user's message
const inputInitHeight = chatInput.scrollHeight;

const createChatLi = (message, className) => {
    // Create a chat <li> element with passed message and className
    const chatLi = document.createElement("li");
    chatLi.classList.add("chat", `${className}`);
    let chatContent = className === "outgoing" ? `<p></p>` : `<span class="fa-solid fa-robot"></span><p></p>`;
    chatLi.innerHTML = chatContent;
    chatLi.querySelector("p").innerText = message;
    return chatLi; // return chat <li> element
}

const generateResponse = (chatElement) => {
    const API_URL = "/api/chatbot";
    const messageElement = chatElement.querySelector("p");

    // Define the properties and message for the API request
    const requestOptions = {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            message: userMessage,
        })
    }

    // Send POST request to API, get response and set the response as paragraph text
    fetch(API_URL, requestOptions).then(res => res.json()).then(data => {
        let msg = data.message;
        
        // --- 0. TRIGGER EMERGENCY MODAL IF DETECTED ---
        if (data.is_emergency) {
            // Wait slightly for the message to appear then show modal
            setTimeout(() => {
                const emergencyModal = new bootstrap.Modal(document.getElementById('emergencyModal'));
                emergencyModal.show();
                if (typeof detectLocation === "function") detectLocation();
            }, 1000);
        }

        // --- Enhanced Markdown Parsing ---
        // 1. Headers (### Title)
        msg = msg.replace(/### (.*?)\n/g, '<h6 class="medical-header">$1</h6>');
        
        // 2. Bold (**text**)
        msg = msg.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        
        // 3. Lists (* Item)
        // Group lists if they are together
        msg = msg.replace(/^\*(.*?)$/gm, '<li class="medical-list-item">$1</li>');
        
        // 4. Inline Code (`code`)
        msg = msg.replace(/`(.*?)`/g, '<code class="medical-code">$1</code>');
        
        // 5. Lines / Horizontal Rules (---)
        msg = msg.replace(/---\n/g, '<hr class="medical-divider">');

        // Final newlines to <br>
        let formattedMessage = msg.replace(/\n/g, '<br>');

        messageElement.innerHTML = formattedMessage;
    }).catch(() => {
        messageElement.classList.add("error");
        messageElement.textContent = "Oops! Something went wrong. Please try again.";
    }).finally(() => chatbox.scrollTo(0, chatbox.scrollHeight));
}

const handleChat = () => {
    userMessage = chatInput.value.trim(); // Get user entered message and remove extra whitespace
    if (!userMessage) return;

    // Clear the input textarea and set its height to default
    chatInput.value = "";
    chatInput.style.height = `${inputInitHeight}px`;

    // Append the user's message to the chatbox
    chatbox.appendChild(createChatLi(userMessage, "outgoing"));
    chatbox.scrollTo(0, chatbox.scrollHeight);

    setTimeout(() => {
        // Display "Thinking..." message while waiting for the response
        const incomingChatLi = createChatLi("Thinking...", "incoming");
        chatbox.appendChild(incomingChatLi);
        chatbox.scrollTo(0, chatbox.scrollHeight);
        generateResponse(incomingChatLi);
    }, 600);
}

chatInput.addEventListener("input", () => {
    // Adjust the height of the input textarea based on its content
    chatInput.style.height = `${inputInitHeight}px`;
    chatInput.style.height = `${chatInput.scrollHeight}px`;
});

chatInput.addEventListener("keydown", (e) => {
    // If Enter key is pressed without Shift key and the window 
    // width is greater than 800px, handle the chat
    if (e.key === "Enter" && !e.shiftKey && window.innerWidth > 800) {
        e.preventDefault();
        handleChat();
    }
});

sendChatBtn.addEventListener("click", handleChat);
closeBtn.addEventListener("click", () => document.body.classList.remove("show-chatbot"));
chatbotToggler.addEventListener("click", () => document.body.classList.toggle("show-chatbot"));
