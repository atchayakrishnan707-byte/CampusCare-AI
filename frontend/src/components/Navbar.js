import React, { useState } from "react";
import { BrandLogoIcon, MenuIcon } from "./Icons";

const NAV_ITEMS = [
  { id: "landing", label: "Overview" },
  { id: "chat", label: "AI Assistant" },
  { id: "faqs", label: "Knowledge Base" },
  { id: "directory", label: "Support Directory" },
];

export default function Navbar({ activeView, onNavigate, health, connectionState }) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleNav = (id) => {
    onNavigate(id);
    setMobileOpen(false);
  };

  const isHealthy =
    connectionState === "connected" &&
    health?.status === "ok" &&
    health?.gemini_configured;

  const statusLabel =
    connectionState === "connecting"
      ? "Connecting..."
      : connectionState === "disconnected"
      ? "Disconnected"
      : health?.gemini_configured
      ? "Connected"
      : "API Key Needed";

  return (
    <header className="cc-navbar">
      <div className="cc-navbar-inner">
        <button
          type="button"
          className="cc-brand"
          onClick={() => handleNav("landing")}
        >
          <span className="cc-brand-badge">
            <BrandLogoIcon size={20} />
          </span>
          <span className="cc-brand-text">
            <strong>CampusCare AI</strong>
            <small>Student Support Platform</small>
          </span>
        </button>

        <nav className={`cc-nav-links ${mobileOpen ? "is-open" : ""}`}>
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`cc-nav-link ${activeView === item.id ? "is-active" : ""}`}
              onClick={() => handleNav(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="cc-navbar-actions">
          <span
            className={`cc-status-pill ${isHealthy ? "is-online" : "is-warn"}`}
            title={
              health
                ? `FAQs: ${health.faq_count} | Gemini: ${
                    health.gemini_configured ? "Configured" : "Key Missing"
                  }`
                : "Checking backend status..."
            }
          >
            <span className="cc-status-dot" />
            {statusLabel}
          </span>

          <button
            type="button"
            className="cc-btn cc-btn-primary cc-btn-sm cc-hide-mobile"
            onClick={() => handleNav("chat")}
          >
            Open Support Chat
          </button>

          <button
            type="button"
            className="cc-mobile-toggle"
            aria-label="Toggle navigation menu"
            onClick={() => setMobileOpen((prev) => !prev)}
          >
            <MenuIcon size={20} />
          </button>
        </div>
      </div>
    </header>
  );
}
