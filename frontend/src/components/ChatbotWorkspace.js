import React, { useEffect, useRef, useState } from "react";
import {
  clearAllChatHistory,
  deleteChatSession,
  fetchChatHistory,
  sendChatMessage,
} from "../api/client";
import {
  ChevronDownIcon,
  PlusIcon,
  SendIcon,
  ShieldCheckIcon,
  SparkleIcon,
  TrashIcon,
} from "./Icons";

function renderInlineFormatting(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return <code key={idx}>{part.slice(1, -1)}</code>;
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

function FormattedMessage({ content }) {
  const lines = content.split("\n");
  const blocks = [];
  let listItems = [];

  const flushList = (keyPrefix) => {
    if (listItems.length > 0) {
      blocks.push(
        <ul key={`${keyPrefix}-ul`} className="cc-msg-list">
          {listItems.map((item, idx) => (
            <li key={idx}>{renderInlineFormatting(item)}</li>
          ))}
        </ul>
      );
      listItems = [];
    }
  };

  lines.forEach((rawLine, index) => {
    const trimmed = rawLine.trim();
    if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
      listItems.push(trimmed.slice(2));
    } else {
      flushList(`line-${index}`);
      if (trimmed) {
        blocks.push(
          <p key={`p-${index}`} className="cc-msg-p">
            {renderInlineFormatting(trimmed)}
          </p>
        );
      }
    }
  });
  flushList("end");

  return <div className="cc-msg-formatted">{blocks}</div>;
}

function SourcesPanel({ sources, topSimilarity, isGrounded }) {
  const [expanded, setExpanded] = useState(false);

  if (!sources || sources.length === 0) {
    return (
      <div className="cc-source-banner is-fallback">
        <ShieldCheckIcon size={14} />
        <span>
          No FAQ exceeded similarity threshold
          {typeof topSimilarity === "number"
            ? ` (best match: ${(topSimilarity * 100).toFixed(1)}%)`
            : ""}
          — directed to College Support.
        </span>
      </div>
    );
  }

  return (
    <div className="cc-sources-wrap">
      <button
        type="button"
        className="cc-sources-toggle"
        onClick={() => setExpanded((prev) => !prev)}
      >
        <span className="cc-sources-badge">
          <ShieldCheckIcon size={14} />
          {isGrounded ? "Grounded in" : "Checked"} {sources.length} FAQ
          {sources.length > 1 ? "s" : ""} (top match{" "}
          {(sources[0].similarity * 100).toFixed(0)}%)
        </span>
        <ChevronDownIcon size={14} />
      </button>

      {expanded && (
        <div className="cc-sources-list">
          {sources.map((src) => (
            <div key={src.id} className="cc-source-item">
              <div className="cc-source-head">
                <span className="cc-source-cat">{src.category}</span>
                <span className="cc-source-score">
                  {(src.similarity * 100).toFixed(1)}% match
                </span>
              </div>
              <div className="cc-source-q">{src.question}</div>
              {src.office && (
                <div className="cc-source-office">
                  {src.office}
                  {src.contact_email ? ` • ${src.contact_email}` : ""}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function ChatbotWorkspace({
  sessions,
  activeSessionId,
  onSelectSession,
  onSessionsChanged,
  suggestedQuestions,
  pendingPrompt,
  onClearPendingPrompt,
  health,
}) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (!activeSessionId) {
      setMessages([]);
      return;
    }

    let active = true;
    setLoadingHistory(true);
    setError("");

    fetchChatHistory(activeSessionId)
      .then((data) => {
        if (active) setMessages(data);
      })
      .catch((err) => {
        if (active) setError(err.message || "Failed to load chat history.");
      })
      .finally(() => {
        if (active) setLoadingHistory(false);
      });

    return () => {
      active = false;
    };
  }, [activeSessionId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const handleSend = async (overrideText = null) => {
    const textToSend = (overrideText ?? input).trim();
    if (!textToSend || sending) return;

    setError("");
    if (overrideText === null) {
      setInput("");
    }

    const tempUserMsg = {
      id: `temp-user-${Date.now()}`,
      role: "user",
      content: textToSend,
      sources: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);
    setSending(true);

    try {
      const response = await sendChatMessage({
        message: textToSend,
        sessionId: activeSessionId,
      });

      const assistantMsg = {
        id: response.assistant_message_id,
        role: "assistant",
        content: response.answer,
        sources: response.sources,
        top_similarity: response.top_similarity,
        is_grounded: response.is_grounded,
        created_at: response.created_at,
      };

      setMessages((prev) => [
        ...prev.filter((m) => m.id !== tempUserMsg.id),
        { ...tempUserMsg, id: response.user_message_id },
        assistantMsg,
      ]);

      if (!activeSessionId) {
        onSelectSession(response.session_id);
      }
      await onSessionsChanged();
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== tempUserMsg.id));
      if (overrideText === null) {
        setInput(textToSend);
      }
      setError(
        err.message || "Unable to reach CampusCare AI backend. Please try again."
      );
    } finally {
      setSending(false);
    }
  };

  useEffect(() => {
    if (pendingPrompt) {
      const promptToRun = pendingPrompt;
      onClearPendingPrompt();
      onSelectSession(null);
      setInput(promptToRun);
    }
  }, [pendingPrompt, onClearPendingPrompt, onSelectSession]);

  const handleNewChat = () => {
    setError("");
    onSelectSession(null);
    setMessages([]);
  };

  const handleClearCurrentChat = async () => {
    if (!activeSessionId) {
      setMessages([]);
      return;
    }
    try {
      await deleteChatSession(activeSessionId);
      onSelectSession(null);
      setMessages([]);
      await onSessionsChanged();
    } catch (err) {
      setError(err.message || "Failed to clear chat.");
    }
  };

  const handleDeleteSession = async (e, sessionId) => {
    e.stopPropagation();
    try {
      await deleteChatSession(sessionId);
      if (activeSessionId === sessionId) {
        onSelectSession(null);
        setMessages([]);
      }
      await onSessionsChanged();
    } catch (err) {
      setError(err.message || "Failed to delete conversation.");
    }
  };

  const handleClearAll = async () => {
    if (sessions.length === 0) return;
    try {
      await clearAllChatHistory();
      onSelectSession(null);
      setMessages([]);
      await onSessionsChanged();
    } catch (err) {
      setError(err.message || "Failed to clear all conversations.");
    }
  };

  const onFormSubmit = (e) => {
    e.preventDefault();
    handleSend();
  };

  return (
    <div className="cc-chat-layout">
      <aside className="cc-chat-sidebar">
        <div className="cc-sidebar-top">
          <button
            type="button"
            className="cc-btn cc-btn-primary cc-btn-full"
            onClick={handleNewChat}
          >
            <PlusIcon size={16} />
            New Conversation
          </button>
        </div>

        <div className="cc-sidebar-section-label">
          <span>Chat History</span>
          {sessions.length > 0 && (
            <button
              type="button"
              className="cc-text-btn"
              onClick={handleClearAll}
            >
              Clear All
            </button>
          )}
        </div>

        <div className="cc-session-list">
          {sessions.length === 0 ? (
            <div className="cc-sidebar-empty">
              No saved conversations yet. Ask a question to start.
            </div>
          ) : (
            sessions.map((session) => (
              <div
                key={session.id}
                role="button"
                tabIndex={0}
                className={`cc-session-item ${
                  activeSessionId === session.id ? "is-active" : ""
                }`}
                onClick={() => onSelectSession(session.id)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") onSelectSession(session.id);
                }}
              >
                <div className="cc-session-info">
                  <span className="cc-session-title">{session.title}</span>
                  <span className="cc-session-meta">
                    {session.message_count} message
                    {session.message_count === 1 ? "" : "s"}
                  </span>
                </div>
                <button
                  type="button"
                  className="cc-icon-btn"
                  aria-label="Delete conversation"
                  onClick={(e) => handleDeleteSession(e, session.id)}
                >
                  <TrashIcon size={14} />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      <section className="cc-chat-main">
        <div className="cc-chat-header">
          <div>
            <h2>CampusCare AI Support Assistant</h2>
            <p>
              Answers grounded in {health?.faq_count || 36} verified college
              FAQs via Gemini RAG
            </p>
          </div>
          <button
            type="button"
            className="cc-btn cc-btn-secondary cc-btn-sm"
            onClick={handleClearCurrentChat}
            disabled={messages.length === 0 && !activeSessionId}
          >
            <TrashIcon size={14} />
            Clear Chat
          </button>
        </div>

        {health && !health.gemini_configured && (
          <div className="cc-alert cc-alert-warn">
            <strong>Gemini API Key Not Configured:</strong> Add{" "}
            <code>GEMINI_API_KEY</code> to <code>backend/.env</code> and restart
            the FastAPI server to enable live RAG responses.
          </div>
        )}

        {error && (
          <div className="cc-alert cc-alert-error">
            <span>{error}</span>
            <button
              type="button"
              className="cc-text-btn"
              onClick={() => setError("")}
            >
              Dismiss
            </button>
          </div>
        )}

        <div className="cc-chat-messages">
          {loadingHistory ? (
            <div className="cc-empty-state">
              <div className="cc-spinner" />
              <p>Loading conversation history...</p>
            </div>
          ) : messages.length === 0 ? (
            <div className="cc-chat-welcome">
              <div className="cc-welcome-icon">
                <SparkleIcon size={24} />
              </div>
              <h3>How can CampusCare AI help you today?</h3>
              <p>
                Ask about admissions, semester fees, exam hall tickets,
                attendance rules, hostel facilities, library access, bus routes,
                or scholarships.
              </p>

              <div className="cc-suggested-grid">
                {suggestedQuestions.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className="cc-suggested-btn"
                    onClick={() => handleSend(item.question)}
                    disabled={sending}
                  >
                    <span className="cc-suggested-cat">{item.category}</span>
                    <span className="cc-suggested-q">{item.question}</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`cc-message-row ${
                  msg.role === "user" ? "is-user" : "is-assistant"
                }`}
              >
                <div className="cc-message-bubble">
                  <div className="cc-message-sender">
                    {msg.role === "user" ? "You (Student)" : "CampusCare AI"}
                  </div>
                  {msg.role === "user" ? (
                    <p className="cc-msg-p">{msg.content}</p>
                  ) : (
                    <>
                      <FormattedMessage content={msg.content} />
                      <SourcesPanel
                        sources={msg.sources}
                        topSimilarity={msg.top_similarity}
                        isGrounded={msg.is_grounded}
                      />
                    </>
                  )}
                </div>
              </div>
            ))
          )}

          {sending && (
            <div className="cc-message-row is-assistant">
              <div className="cc-message-bubble cc-loading-bubble">
                <div className="cc-spinner cc-spinner-sm" />
                <span>
                  Searching FAQ embeddings &amp; generating grounded answer...
                </span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <form className="cc-chat-input-bar" onSubmit={onFormSubmit}>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question about admissions, fees, exams, hostel, library, or scholarships..."
            disabled={sending}
            maxLength={2000}
            aria-label="Student question input"
          />
          <button
            type="submit"
            className="cc-btn cc-btn-primary"
            disabled={sending || !input.trim()}
          >
            <SendIcon size={16} />
            <span>{sending ? "Sending..." : "Send"}</span>
          </button>
        </form>
      </section>
    </div>
  );
}
