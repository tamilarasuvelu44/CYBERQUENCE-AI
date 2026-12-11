"use client";

import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import { api } from "../api";
import Layout from "../components/Layout";
import { Button, Card, PageHeader, StatusBadge } from "../components/ui";
import "./Assistant.css";

type Message = { role: "user" | "assistant"; content: string };
type ConsentState = { granted: boolean };
type ChatResponse = { reply: string; provider: string; model: string; stored: boolean };

function messageFor(error: unknown) {
  return error instanceof Error ? error.message : "The request failed. Please try again.";
}

export default function Assistant() {
  const [consent, setConsent] = useState<boolean | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [provider, setProvider] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    api<ConsentState>("/privacy/consent/cloud-ai")
      .then((result) => { if (active) setConsent(result.granted); })
      .catch((loadError: unknown) => { if (active) setError(messageFor(loadError)); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, busy]);

  async function updateConsent(granted: boolean) {
    const previous = consent;
    setConsent(granted);
    setError("");
    try {
      const result = await api<ConsentState>("/privacy/consent/cloud-ai", {
        method: "PUT",
        body: JSON.stringify({ granted }),
      });
      setConsent(result.granted);
    } catch (consentError) {
      setConsent(previous);
      setError(messageFor(consentError));
    }
  }

  async function send(event: FormEvent) {
    event.preventDefault();
    const content = draft.trim();
    if (!content || !consent || busy) return;
    const nextMessages = [...messages, { role: "user" as const, content }];
    setMessages(nextMessages);
    setDraft("");
    setBusy(true);
    setError("");
    try {
      const result = await api<ChatResponse>("/assistant/chat", {
        method: "POST",
        body: JSON.stringify({ messages: nextMessages.slice(-10) }),
      });
      setMessages([...nextMessages, { role: "assistant", content: result.reply }]);
      setProvider(result.model);
    } catch (chatError) {
      setMessages(messages);
      setDraft(content);
      setError(messageFor(chatError));
    } finally {
      setBusy(false);
    }
  }

  function handleComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  }

  return (
    <Layout dashboard>
      <PageHeader
        title="AI assistant"
        description="Ask a cybersecurity question, or ask what a scan result means."
        actions={<StatusBadge variant={consent ? "success" : "neutral"}>{consent ? "Cloud AI enabled" : "Consent required"}</StatusBadge>}
      />

      <Card className="assistant-privacy-card">
        <div>
          <h2>Cloud AI privacy</h2>
          <p>Your messages and recent chat context are sent to Cloudflare Workers AI to generate replies. CYBERQUENCE does not save this conversation. Avoid passwords, one-time codes, payment details, and other secrets. You can turn this off at any time.</p>
        </div>
        <label className="assistant-consent-toggle">
          <input
            type="checkbox"
            checked={consent === true}
            disabled={consent === null || busy}
            onChange={(event) => void updateConsent(event.target.checked)}
          />
          <span>I agree to send my chat messages to Cloudflare Workers AI.</span>
        </label>
      </Card>

      <Card className="assistant-chat-card">
        <div className="assistant-chat-heading">
          <div>
            <h2>Ask CYBERQUENCE</h2>
            <p>Replies are decision support. Verify important claims through official sources.</p>
          </div>
          <Button variant="subtle" size="sm" onClick={() => { setMessages([]); setError(""); setProvider(""); }} disabled={busy || messages.length === 0}>Clear chat</Button>
        </div>

        <div className="assistant-transcript" aria-live="polite" aria-label="Conversation">
          {messages.length === 0 ? (
            <div className="assistant-welcome">
              <span className="assistant-orb" aria-hidden="true">AI</span>
              <h3>What would you like help with?</h3>
              <p>Ask about a suspicious message, a security concept, or the evidence in a scan report.</p>
            </div>
          ) : messages.map((message, index) => (
            <article className={`assistant-message assistant-message--${message.role}`} key={`${index}-${message.role}`}>
              <p className="assistant-message-role">{message.role === "user" ? "You" : "CYBERQUENCE AI"}</p>
              <p className="assistant-message-content">{message.content}</p>
            </article>
          ))}
          {busy && <p className="assistant-typing" role="status">Thinking…</p>}
          <div ref={bottomRef} />
        </div>

        {error && <p className="assistant-error" role="alert">{error}</p>}
        <form className="assistant-composer" onSubmit={(event) => void send(event)}>
          <label className="sr-only" htmlFor="assistant-question">Your question</label>
          <textarea
            id="assistant-question"
            className="input"
            rows={3}
            maxLength={2000}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={handleComposerKeyDown}
            placeholder={consent ? "Ask your question…" : "Enable Cloud AI consent to start a chat."}
            disabled={!consent || busy}
          />
          <div className="assistant-composer-footer">
            <span>{provider ? `Powered by ${provider}` : "Enter to send · Shift+Enter for a new line"}</span>
            <Button type="submit" disabled={!consent || busy || !draft.trim()}>{busy ? "Replying…" : "Send"}</Button>
          </div>
        </form>
      </Card>
    </Layout>
  );
}
