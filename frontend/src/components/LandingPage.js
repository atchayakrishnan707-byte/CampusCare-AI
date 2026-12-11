import React from "react";
import { ShieldCheckIcon, SparkleIcon } from "./Icons";

const RAG_STEPS = [
  {
    step: "01",
    title: "Vector Knowledge Indexing",
    description:
      "Verified college policies across 9 departments are embedded using Gemini Embeddings and stored in our retrieval index.",
  },
  {
    step: "02",
    title: "Cosine Similarity Retrieval",
    description:
      "Every student question is embedded and matched against official FAQ vectors to retrieve only high-confidence sources.",
  },
  {
    step: "03",
    title: "Grounded Gemini Synthesis",
    description:
      "Gemini generates a clear answer strictly from retrieved records—or directs you to campus support if a policy isn't covered.",
  },
];

export default function LandingPage({
  categories,
  health,
  onOpenChat,
  onSelectCategory,
}) {
  return (
    <div className="cc-landing">
      <section className="cc-hero">
        <div className="cc-hero-content">
          <div className="cc-hero-eyebrow">
            <SparkleIcon size={14} />
            <span>Verified Retrieval-Augmented Generation (RAG) Support</span>
          </div>
          <h1>
            Instant, Accurate Answers for Every{" "}
            <span className="cc-gradient-text">Student Support</span> Question
          </h1>
          <p className="cc-hero-subtitle">
            CampusCare AI connects students directly to verified university
            policies—covering admissions, tuition fees, exam schedules, hostels,
            scholarships, and academic regulations—without guesswork.
          </p>

          <div className="cc-hero-cta">
            <button
              type="button"
              className="cc-btn cc-btn-primary cc-btn-lg"
              onClick={() => onOpenChat()}
            >
              Launch AI Assistant
            </button>
            <button
              type="button"
              className="cc-btn cc-btn-secondary cc-btn-lg"
              onClick={() => onSelectCategory("All")}
            >
              Browse FAQ Knowledge Base
            </button>
          </div>

          <div className="cc-hero-metrics">
            <div className="cc-metric-card">
              <strong>{health?.faq_count || 36}+</strong>
              <span>Verified FAQ Policies</span>
            </div>
            <div className="cc-metric-card">
              <strong>{categories.length || 9}</strong>
              <span>Campus Departments</span>
            </div>
            <div className="cc-metric-card">
              <strong>100%</strong>
              <span>Source-Grounded Answers</span>
            </div>
          </div>
        </div>
      </section>

      <section className="cc-section">
        <div className="cc-section-header">
          <span className="cc-section-tag">Architecture</span>
          <h2>How CampusCare RAG Works</h2>
          <p>
            Unlike generic chatbots, CampusCare AI retrieves official college
            documentation before generating any response.
          </p>
        </div>

        <div className="cc-grid-3">
          {RAG_STEPS.map((item) => (
            <div key={item.step} className="cc-card cc-step-card">
              <span className="cc-step-num">{item.step}</span>
              <h3>{item.title}</h3>
              <p>{item.description}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="cc-section cc-section-muted">
        <div className="cc-section-header">
          <span className="cc-section-tag">Support Coverage</span>
          <h2>Explore Student Support Categories</h2>
          <p>
            Select any department below to browse official FAQs or ask the AI
            assistant directly.
          </p>
        </div>

        <div className="cc-grid-3">
          {categories.map((cat) => (
            <button
              key={cat.name}
              type="button"
              className="cc-card cc-category-card"
              onClick={() => onSelectCategory(cat.name)}
            >
              <div className="cc-category-top">
                <ShieldCheckIcon size={18} />
                <span className="cc-pill">{cat.count} FAQs</span>
              </div>
              <h3>{cat.name}</h3>
              <span className="cc-card-link">View policies &rarr;</span>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
