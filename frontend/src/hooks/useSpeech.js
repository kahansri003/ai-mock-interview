import { useEffect, useRef, useState, useCallback } from "react";
import fixWebmDuration from "fix-webm-duration";

// Browser speech recognition. Works in Chrome and Edge. Firefox does not support it.
const SR = typeof window !== "undefined" && (window.SpeechRecognition || window.webkitSpeechRecognition);

export function speak(text) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.rate = 0.95;
  u.lang = "en-US";
  window.speechSynthesis.speak(u);
}

export function useSpeech() {
  const recRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const chunksRef = useRef([]);
  const finalRef = useRef("");
  const startedAt = useRef(0);
  const audioUrlRef = useRef("");
  const resetRequestedRef = useRef(false);
  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState("");
  const [audioUrl, setAudioUrl] = useState("");

  // timer shown while recording
  useEffect(() => {
    if (!listening) return;
    const t = setInterval(() => setSeconds((Date.now() - startedAt.current) / 1000), 250);
    return () => clearInterval(t);
  }, [listening]);

  const start = useCallback(() => {
    if (!SR) {
      setError("Speech recognition is not supported in this browser.");
    }
    setError(SR ? "" : "Speech recognition is not supported. Your recording may still work; type the transcript below.");
    let rec;
    if (SR) {
      try {
        rec = new SR();
        rec.lang = "en-US";
        rec.continuous = true;
        rec.interimResults = true;
      } catch (e) {
        setError("Speech recognition could not start. Type your answer below.");
      }
    }

    if (rec) {
      rec.onresult = (e) => {
        let interim = "";
        for (let i = e.resultIndex; i < e.results.length; i++) {
          const text = e.results[i][0].transcript;
          if (e.results[i].isFinal) finalRef.current += text + " ";
          else interim += text;
        }
        setTranscript((finalRef.current + interim).trim());
      };
      rec.onerror = (e) => {
        if (e.error === "not-allowed") setError("Microphone blocked. Allow mic access in the browser address bar.");
        else if (e.error === "network") setError("Speech service network error: Chrome could not reach its recognition service. Audio recording can continue; type or paste the transcript below.");
        else if (e.error === "audio-capture") setError("No microphone was found or it is unavailable.");
        else if (e.error === "service-not-allowed") setError("The browser's speech service is blocked. Type your answer below.");
        else if (e.error !== "no-speech" && e.error !== "aborted") setError(`Speech error: ${e.error}. You can type your answer below.`);
      };
      recRef.current = rec;
    }

    if (!startedAt.current || !finalRef.current) startedAt.current = Date.now();
    if (rec) {
      try { rec.start(); } catch (e) { setError("Speech recognition could not start. Type your answer below."); }
    }
    setListening(true);

    if (navigator.mediaDevices?.getUserMedia && window.MediaRecorder) {
      navigator.mediaDevices.getUserMedia({ audio: true }).then((stream) => {
        mediaStreamRef.current = stream;
        chunksRef.current = [];
        const recorder = new MediaRecorder(stream);
        mediaRecorderRef.current = recorder;
        recorder.ondataavailable = (e) => { if (e.data.size) chunksRef.current.push(e.data); };
        recorder.onstop = () => {
          stream.getTracks().forEach((track) => track.stop());
          mediaStreamRef.current = null;
          const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
          if (resetRequestedRef.current) {
            resetRequestedRef.current = false;
            chunksRef.current = [];
            return;
          }
          if (!blob.size) {
            setError("The recording was empty. Check microphone access and try again.");
            return;
          }
          const durationMs = Math.max(100, (Date.now() - startedAt.current));
          fixWebmDuration(blob, durationMs, (fixedBlob) => {
            setAudioUrl((old) => {
              if (old) URL.revokeObjectURL(old);
              const url = URL.createObjectURL(fixedBlob);
              audioUrlRef.current = url;
              return url;
            });
          }, { logger: false });
        };
        recorder.start(250);
      }).catch(() => setError("Microphone access was blocked or unavailable."));
    }
  }, []);

  const stop = useCallback(() => {
    recRef.current?.stop();
    if (mediaRecorderRef.current?.state === "recording") mediaRecorderRef.current.stop();
    setSeconds((Date.now() - startedAt.current) / 1000);
    setListening(false);
  }, []);

  const reset = useCallback(() => {
    recRef.current?.abort();
    resetRequestedRef.current = mediaRecorderRef.current?.state === "recording";
    if (mediaRecorderRef.current?.state === "recording") mediaRecorderRef.current.stop();
    mediaStreamRef.current?.getTracks().forEach((track) => track.stop());
    finalRef.current = "";
    chunksRef.current = [];
    if (audioUrlRef.current) URL.revokeObjectURL(audioUrlRef.current);
    audioUrlRef.current = "";
    setAudioUrl("");
    startedAt.current = 0;
    setTranscript("");
    setSeconds(0);
    setListening(false);
    setError("");
  }, []);

  const setTranscriptFromUser = useCallback((text) => {
    finalRef.current = text;
    setTranscript(text);
  }, []);

  const deleteAudio = useCallback(() => {
    if (audioUrlRef.current) URL.revokeObjectURL(audioUrlRef.current);
    audioUrlRef.current = "";
    setAudioUrl("");
  }, []);

  useEffect(() => () => {
    if (audioUrlRef.current) URL.revokeObjectURL(audioUrlRef.current);
  }, []);

  return { supported: !!SR, listening, transcript, setTranscript: setTranscriptFromUser, seconds, error, audioUrl, start, stop, reset, deleteAudio };
}
