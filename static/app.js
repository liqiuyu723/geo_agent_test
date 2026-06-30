const chat = document.getElementById("chat");
const form = document.getElementById("composer");
const input = document.getElementById("question");
const sendBtn = document.getElementById("send");
const samplesEl = document.getElementById("samples");

function addMessage(text, who, extraHtml) {
  const msg = document.createElement("div");
  msg.className = `msg ${who}`;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;
  if (extraHtml) {
    const extra = document.createElement("div");
    extra.innerHTML = extraHtml;
    bubble.appendChild(extra);
  }
  msg.appendChild(bubble);
  chat.appendChild(msg);
  chat.scrollTop = chat.scrollHeight;
}

async function ask(question) {
  addMessage(question, "user");
  input.value = "";
  sendBtn.disabled = true;
  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await res.json();

    let extra = "";
    if (data.matched && data.best) {
      const conf = Math.round(data.best.confidence * 100);
      extra += `<div class="meta-line">Topic: ${escapeHtml(data.best.topic)} · confidence ${conf}%</div>`;
      if (data.related && data.related.length) {
        const items = data.related
          .map((r) => `<li>${escapeHtml(r.question)}</li>`)
          .join("");
        extra += `<div class="related"><b>Related:</b><ul>${items}</ul></div>`;
      }
    }
    addMessage(data.answer, "bot", extra);
  } catch (err) {
    addMessage("Sorry, I couldn't reach the server. Is the app running?", "bot");
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
}

function escapeHtml(s) {
  const div = document.createElement("div");
  div.textContent = s;
  return div.innerHTML;
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const q = input.value.trim();
  if (q) ask(q);
});

// Load sample questions from the KB topics endpoint.
async function loadSamples() {
  try {
    const res = await fetch("/api/topics");
    const data = await res.json();
    const questions = [];
    for (const topic of Object.keys(data.topics)) {
      questions.push(data.topics[topic][0]);
    }
    questions.slice(0, 6).forEach((q) => {
      const chip = document.createElement("button");
      chip.className = "chip";
      chip.type = "button";
      chip.textContent = q;
      chip.addEventListener("click", () => ask(q));
      samplesEl.appendChild(chip);
    });
  } catch (err) {
    /* samples are optional */
  }
}

loadSamples();
input.focus();
