import React, { useCallback, useEffect, useState } from "react";
import {
  fetchCategories,
  fetchChatSessions,
  fetchHealth,
  fetchSuggestedQuestions,
} from "./api/client";
import ChatbotWorkspace from "./components/ChatbotWorkspace";
import FAQKnowledgeBase from "./components/FAQKnowledgeBase";
import LandingPage from "./components/LandingPage";
import Navbar from "./components/Navbar";
import SupportDirectory from "./components/SupportDirectory";
import "./styles/campuscare.css";

export default function App() {
  const [activeView, setActiveView] = useState("landing");
  const [health, setHealth] = useState(null);
  const [connectionState, setConnectionState] = useState("connecting");
  const [categories, setCategories] = useState([]);
  const [suggestedQuestions, setSuggestedQuestions] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [selectedFaqCategory, setSelectedFaqCategory] = useState("All");
  const [pendingPrompt, setPendingPrompt] = useState("");

  const refreshSessions = useCallback(async () => {
    try {
      const data = await fetchChatSessions();
      setSessions(data);
    } catch {
      // Handled gracefully when backend is offline
    }
  }, []);

  useEffect(() => {
    fetchHealth()
      .then((data) => {
        setHealth(data);
        setConnectionState("connected");
      })
      .catch(() => {
        setHealth(null);
        setConnectionState("disconnected");
      });
    fetchCategories().then(setCategories).catch(() => setCategories([]));
    fetchSuggestedQuestions(6)
      .then(setSuggestedQuestions)
      .catch(() => setSuggestedQuestions([]));
    refreshSessions();
  }, [refreshSessions]);

  const handleSelectCategoryFromLanding = (categoryName) => {
    setSelectedFaqCategory(categoryName);
    setActiveView("faqs");
  };

  const handleAskQuestionFromFAQ = (question) => {
    setPendingPrompt(question);
    setActiveView("chat");
  };

  const handleClearPendingPrompt = useCallback(() => {
    setPendingPrompt("");
  }, []);

  return (
    <div className="cc-app">
      <Navbar
        activeView={activeView}
        onNavigate={setActiveView}
        health={health}
        connectionState={connectionState}
      />

      <main className="cc-main">
        {activeView === "landing" && (
          <LandingPage
            categories={categories}
            health={health}
            onOpenChat={() => setActiveView("chat")}
            onSelectCategory={handleSelectCategoryFromLanding}
          />
        )}

        {activeView === "chat" && (
          <ChatbotWorkspace
            sessions={sessions}
            activeSessionId={activeSessionId}
            onSelectSession={setActiveSessionId}
            onSessionsChanged={refreshSessions}
            suggestedQuestions={suggestedQuestions}
            pendingPrompt={pendingPrompt}
            onClearPendingPrompt={handleClearPendingPrompt}
            health={health}
          />
        )}

        {activeView === "faqs" && (
          <FAQKnowledgeBase
            categories={categories}
            selectedCategory={selectedFaqCategory}
            onSelectCategory={setSelectedFaqCategory}
            onAskQuestion={handleAskQuestionFromFAQ}
          />
        )}

        {activeView === "directory" && (
          <SupportDirectory
            health={health}
            sessionCount={sessions.length}
            onOpenChat={() => setActiveView("chat")}
          />
        )}
      </main>
    </div>
  );
}
