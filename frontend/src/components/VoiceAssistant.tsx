import { useState, useRef, useCallback } from "react";
import { TOKEN_STORAGE_KEY } from "../api/client";

const API_URL = import.meta.env.VITE_VOICE_API_URL ?? "http://127.0.0.1:8766";
const REQUEST_TIMEOUT_MS = 100_000;
const RECORDING_TYPES = [
  "audio/webm;codecs=opus",
  "audio/webm",
  "audio/mp4",
];

type Status = "idle" | "listening" | "processing" | "speaking";
type Message = { type: "user" | "assistant"; text: string };
type StreamEvent = {
  type: "stage" | "complete" | "error";
  stage?: "transcribing" | "thinking" | "synthesizing";
  transcript?: string;
  response?: string;
  result?: { transcript?: string; response?: string; audio_base64?: string };
  error?: string;
};

const STAGE_LABELS = {
  transcribing: "Transcribing your request",
  thinking: "Understanding your request",
  synthesizing: "Preparing your reply",
} as const;

export default function VoiceAssistant() {
  const [status, setStatus] = useState<Status>("idle");
  const [messages, setMessages] = useState<Message[]>([]);
  const [partial, setPartial] = useState("");
  const mrRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const toggleRecording = useCallback(async () => {
    if (status === "idle") {
      try {
        if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
          throw new Error("This browser does not support microphone recording.");
        }

        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const mimeType = RECORDING_TYPES.find((type) => MediaRecorder.isTypeSupported(type));
        if (!mimeType) {
          stream.getTracks().forEach((track) => track.stop());
          throw new Error("This browser does not support a compatible audio format.");
        }

        chunksRef.current = [];
        const mr = new MediaRecorder(stream, { mimeType });
        mrRef.current = mr;
        setStatus("listening");
        setPartial("Listening...");

        mr.ondataavailable = (event) => {
          if (event.data.size > 0) chunksRef.current.push(event.data);
        };

        mr.onerror = () => {
          stream.getTracks().forEach((track) => track.stop());
          setStatus("idle");
          setPartial("Recording failed. Please try again.");
        };

        mr.onstop = async () => {
          stream.getTracks().forEach((track) => track.stop());
          mrRef.current = null;

          const chunks = chunksRef.current;
          chunksRef.current = [];
          if (chunks.length === 0) {
            setStatus("idle");
            setPartial("No audio was recorded. Hold the button a little longer.");
            return;
          }

          setStatus("processing");
          setPartial("Processing...");
          const blob = new Blob(chunks, { type: mimeType });
          const extension = mimeType.startsWith("audio/mp4") ? "m4a" : "webm";
          const formData = new FormData();
          formData.append("audio", blob, `recording.${extension}`);

          let timeoutId: number | undefined;
          try {
            const controller = new AbortController();
            timeoutId = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
            const token = localStorage.getItem(TOKEN_STORAGE_KEY);
            const res = await fetch(`${API_URL}/stream`, {
              method: "POST",
              body: formData,
              signal: controller.signal,
              headers: token ? { Authorization: `Bearer ${token}` } : undefined,
            });
            if (!res.ok) {
              const data = await res.json().catch(() => ({}));
              throw new Error(data.error || `Voice server returned ${res.status}.`);
            }
            if (!res.body) throw new Error("Voice server returned an empty stream.");

            const reader = res.body.getReader();
            const decoder = new TextDecoder();
            let buffer = "";
            let responseData: StreamEvent["result"];
            let turnShown = false;
            const handleEvent = (event: StreamEvent) => {
              if (event.type === "error") throw new Error(event.error || "Voice request failed.");
              if (event.type === "stage" && event.stage) {
                setPartial(STAGE_LABELS[event.stage]);
                if (event.stage === "thinking" && event.transcript && !turnShown) {
                  setMessages((prev) => [
                    ...prev,
                    { type: "user", text: event.transcript! },
                  ]);
                  turnShown = true;
                }
                if (event.stage === "synthesizing" && event.response) {
                  setMessages((prev) => [...prev, { type: "assistant", text: event.response! }]);
                  window.dispatchEvent(new Event("bankco:data-changed"));
                }
              }
              if (event.type === "complete") responseData = event.result;
            };

            while (true) {
              const { value, done } = await reader.read();
              buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
              const lines = buffer.split("\n");
              buffer = lines.pop() || "";
              for (const line of lines) {
                if (line.trim()) handleEvent(JSON.parse(line) as StreamEvent);
              }
              if (done) break;
            }
            if (buffer.trim()) handleEvent(JSON.parse(buffer) as StreamEvent);
            window.clearTimeout(timeoutId);
            const data = responseData;
            if (!data) throw new Error("Voice server ended without a response.");

            if (data.audio_base64) {
              setStatus("speaking");
              const binary = atob(data.audio_base64);
              const bytes = new Uint8Array(binary.length);
              for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
              const audioBlob = new Blob([bytes], { type: "audio/wav" });
              const url = URL.createObjectURL(audioBlob);
              if (audioRef.current) audioRef.current.pause();
              const audio = new Audio(url);
              audioRef.current = audio;
              audio.onended = () => {
                URL.revokeObjectURL(url);
                setStatus("idle");
              };
              await audio.play();
            } else {
              setStatus("idle");
              setPartial("");
            }
          } catch (error) {
            if (timeoutId !== undefined) window.clearTimeout(timeoutId);
            const message = error instanceof DOMException && error.name === "AbortError"
              ? "Voice processing timed out. Please try again."
              : error instanceof Error ? error.message : "Voice request failed.";
            setMessages((prev) => [...prev, { type: "assistant", text: `⚠ ${message}` }]);
            setStatus("idle");
            setPartial("");
          }
        };

        // A timeslice ensures dataavailable fires before stop, including short recordings.
        mr.start(250);
      } catch (error) {
        const message = error instanceof Error ? error.message : "Could not access the microphone.";
        setMessages((prev) => [...prev, { type: "assistant", text: `⚠ ${message}` }]);
        setStatus("idle");
        setPartial("");
      }
    } else if (status === "listening") {
      mrRef.current?.stop();
    }
  }, [status]);

  const isOpen = status !== "idle" || messages.length > 0;

  return (
    <div className="fixed bottom-6 right-6 z-50 flex flex-col items-end gap-3">
      {isOpen && (
        <div className="w-80 max-h-96 overflow-y-auto rounded-2xl bg-white shadow-2xl border border-gray-200 flex flex-col animate-in fade-in slide-in-from-bottom-2 duration-200">
          <div className="px-4 py-3 border-b border-gray-100 bg-indigo-50 rounded-t-2xl flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${status === "idle" ? "bg-indigo-400" : status === "speaking" ? "bg-emerald-500 animate-pulse" : "bg-amber-500 animate-pulse"}`} />
              <span className="text-sm font-semibold text-indigo-700">Voice Assistant</span>
            </div>
            <button onClick={() => { setMessages([]); setStatus("idle"); setPartial(""); }} className="text-xs text-gray-400 hover:text-gray-600">
              Clear
            </button>
          </div>
          <div className="flex-1 px-4 py-3 space-y-3 min-h-[120px] max-h-64 overflow-y-auto">
            {messages.map((m, i) => (
              <div key={i} className={`flex ${m.type === "user" ? "justify-end" : "justify-start"}`}>
                <div className={`max-w-[85%] rounded-xl px-3 py-2 text-sm ${m.type === "user" ? "bg-indigo-600 text-white rounded-br-sm" : "bg-gray-100 text-gray-800 rounded-bl-sm"}`}>
                  {m.text}
                </div>
              </div>
            ))}
            {partial && (
              <div className="flex justify-start">
                <div className="bg-gray-50 text-gray-500 text-sm px-3 py-2 rounded-xl flex items-center gap-2">
                  <span className="flex gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce [animation-delay:-0.2s]" />
                    <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce [animation-delay:-0.1s]" />
                    <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce" />
                  </span>
                  <span>{partial}</span>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      <button
        onClick={toggleRecording}
        disabled={status === "processing"}
        className={`w-16 h-16 rounded-full flex items-center justify-center shadow-2xl transition-all duration-300 hover:scale-110 active:scale-95
          ${status === "idle" ? "bg-indigo-600 hover:bg-indigo-700" : ""}
          ${status === "listening" ? "bg-red-500 scale-110" : ""}
          ${status === "processing" ? "bg-amber-500" : ""}
          ${status === "speaking" ? "bg-green-500 animate-pulse" : ""}`}
        aria-label={status === "listening" ? "Stop recording" : "Start recording"}
      >
        {status === "listening" ? (
          <div className="flex items-end gap-[2px] h-6">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="w-[3px] bg-white rounded-full animate-pulse" style={{ height: `${6 + Math.random() * 14}px`, animationDelay: `${i * 0.15}s`, animationDuration: "0.5s" }} />
            ))}
          </div>
        ) : (
          <svg className="w-7 h-7 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            {status === "idle" && <><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" x2="12" y1="19" y2="22"/></>}
            {status === "processing" && <><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></>}
            {status === "speaking" && <><path d="M2 12h2"/><path d="M6 8v8"/><path d="M10 5v14"/><path d="M14 8v8"/><path d="M18 12h2"/></>}
          </svg>
        )}
      </button>
    </div>
  );
}
