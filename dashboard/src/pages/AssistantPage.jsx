import { useEffect, useRef, useState } from "react";
import SellerLayout from "../components/SellerLayout";
import { API_URL, api, downloadLabel, getToken } from "../api";

// The same assistant as on WhatsApp, inside the website. Every message goes
// through POST /api/chat, so orders, stock, product setup and labels work
// exactly as they do on WhatsApp. Also the backup if WhatsApp is down.

const EXAMPLES = [
  "Ramesh Stores wants 24 mango pickle 200g jars by Friday",
  "Made 30 jars of mango pickle 200g today",
  "Add product",
  "help",
];

function Bubble({ message, onButton, busy }) {
  const mine = message.from === "me";
  return (
    <div className={`flex ${mine ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm shadow-sm ${
          mine ? "rounded-br-sm bg-[#DCF8C6] text-gray-800" : "rounded-bl-sm bg-white text-gray-800"
        }`}
      >
        {message.voice && <p className="mb-1 text-xs text-gray-500">🎤 Voice note</p>}
        {(message.text || message.caption) && (
          <p className="whitespace-pre-line">{message.text || message.caption}</p>
        )}

        {message.kind === "document" && (
          <button
            type="button"
            disabled={!message.label_id}
            onClick={() =>
              downloadLabel(message.label_id, `label-${message.label_id}.pdf`).catch(() => {})
            }
            className="mt-2 flex items-center gap-2 rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-left text-xs font-semibold text-[#173D30] hover:bg-gray-100 disabled:opacity-50"
          >
            📄 Download label PDF
          </button>
        )}

        {message.buttons?.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            {message.buttons.map((button) => (
              <button
                key={button.id}
                type="button"
                disabled={busy || message.answered}
                onClick={() => onButton(message, button)}
                className="rounded-full border border-[#245C43] px-4 py-1.5 text-xs font-semibold text-[#245C43] hover:bg-green-50 disabled:opacity-40"
              >
                {button.title}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default function AssistantPage() {
  const [messages, setMessages] = useState([
    {
      id: "hello",
      from: "bot",
      text: "Namaste! I'm your Ruchi-Setu assistant. Type an order, a new batch, or 'add product' — just like on WhatsApp.",
    },
  ]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const recorderRef = useRef(null);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const addBotReplies = (replies) =>
    setMessages((previous) => [
      ...previous,
      ...replies.map((r, i) => ({ ...r, id: `${Date.now()}-${i}`, from: "bot" })),
    ]);

  const sendText = async (value) => {
    const clean = value.trim();
    if (!clean || busy) return;
    setText("");
    setMessages((previous) => [...previous, { id: `me-${Date.now()}`, from: "me", text: clean }]);
    setBusy(true);
    try {
      addBotReplies(await api("/api/chat", { method: "POST", body: { text: clean } }));
    } catch (error) {
      addBotReplies([{ text: `⚠️ ${error.message}` }]);
    } finally {
      setBusy(false);
    }
  };

  const tapButton = async (message, button) => {
    setMessages((previous) =>
      previous
        .map((m) => (m.id === message.id ? { ...m, answered: true } : m))
        .concat({ id: `me-${Date.now()}`, from: "me", text: button.title })
    );
    setBusy(true);
    try {
      addBotReplies(await api("/api/chat", { method: "POST", body: { button: button.id } }));
    } catch (error) {
      addBotReplies([{ text: `⚠️ ${error.message}` }]);
    } finally {
      setBusy(false);
    }
  };

  // Voice note: record in the browser, the backend turns it into text.
  const toggleRecording = async () => {
    if (recording) {
      recorderRef.current?.stop();
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      addBotReplies([{ text: "⚠️ This browser cannot record audio. Please type instead." }]);
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks = [];
      recorder.ondataavailable = (event) => chunks.push(event.data);
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        setRecording(false);
        const type = recorder.mimeType || "audio/webm";
        const blob = new Blob(chunks, { type });
        // Safari records mp4, Chrome/Firefox webm or ogg: name the file to match.
        const ext = type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm";
        const form = new FormData();
        form.append("audio", blob, `voice.${ext}`);
        setBusy(true);
        try {
          const response = await fetch(`${API_URL}/api/chat/voice`, {
            method: "POST",
            headers: { Authorization: `Bearer ${getToken()}` },
            body: form,
          });
          const data = await response.json().catch(() => null);
          if (!response.ok) throw new Error(data?.detail || "Could not understand the voice note.");
          setMessages((previous) => [
            ...previous,
            { id: `me-${Date.now()}`, from: "me", voice: true, text: data.transcript },
          ]);
          addBotReplies(data.replies);
        } catch (error) {
          addBotReplies([{ text: `⚠️ ${error.message}` }]);
        } finally {
          setBusy(false);
        }
      };
      recorderRef.current = recorder;
      recorder.start();
      setRecording(true);
    } catch {
      addBotReplies([{ text: "⚠️ Microphone permission was not given." }]);
    }
  };

  return (
    <SellerLayout>
      <div className="mx-auto flex h-[calc(100vh-4rem)] max-w-3xl flex-col">
        <div className="mb-4">
          <p className="text-sm font-semibold tracking-wide text-[#D96B32]">ASSISTANT</p>
          <h1 className="text-3xl font-bold text-[#173D30]">Chat with Ruchi-Setu</h1>
          <p className="mt-1 text-sm text-gray-500">
            The same assistant as on WhatsApp. Orders and stock you add here show up
            everywhere.
          </p>
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto rounded-2xl border border-[#EAE4D8] bg-[#ECE5DD] p-4">
          {messages.map((message) => (
            <Bubble key={message.id} message={message} onButton={tapButton} busy={busy} />
          ))}
          {busy && <p className="text-center text-xs text-gray-500">Ruchi-Setu is typing…</p>}
          <div ref={endRef} />
        </div>

        <div className="mt-3 flex flex-wrap gap-2">
          {EXAMPLES.map((example) => (
            <button
              key={example}
              type="button"
              disabled={busy}
              onClick={() => sendText(example)}
              className="rounded-full border border-[#EAE4D8] bg-white px-3 py-1 text-xs text-gray-600 hover:bg-gray-50 disabled:opacity-50"
            >
              {example}
            </button>
          ))}
        </div>

        <form
          onSubmit={(event) => {
            event.preventDefault();
            sendText(text);
          }}
          className="mt-3 flex gap-2"
        >
          <input
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="Type a message"
            aria-label="Message"
            className="flex-1 rounded-full border border-gray-300 bg-white px-5 py-3 outline-none focus:border-[#245C43]"
          />
          <button
            type="button"
            onClick={toggleRecording}
            disabled={busy && !recording}
            title={recording ? "Stop and send" : "Record a voice note"}
            className={`rounded-full px-4 py-3 text-white ${
              recording ? "animate-pulse bg-red-600" : "bg-[#245C43] hover:bg-[#173D30]"
            } disabled:bg-gray-400`}
          >
            {recording ? "■" : "🎤"}
          </button>
          <button
            type="submit"
            disabled={busy || !text.trim()}
            className="rounded-full bg-[#173D30] px-6 py-3 font-semibold text-white hover:bg-[#245C43] disabled:bg-gray-400"
          >
            Send
          </button>
        </form>
      </div>
    </SellerLayout>
  );
}
