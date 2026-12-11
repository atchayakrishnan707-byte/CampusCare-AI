import React, { useEffect, useState } from "react";
import { fetchFAQs } from "../api/client";
import { ChevronDownIcon, SearchIcon, SparkleIcon } from "./Icons";

export default function FAQKnowledgeBase({
  categories,
  selectedCategory,
  onSelectCategory,
  onAskQuestion,
}) {
  const [search, setSearch] = useState("");
  const [faqs, setFaqs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [openId, setOpenId] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");

    fetchFAQs({ category: selectedCategory, search })
      .then((data) => {
        if (!active) return;
        setFaqs(data);
        if (data.length > 0) {
          setOpenId((prev) =>
            data.some((item) => item.id === prev) ? prev : data[0].id
          );
        } else {
          setOpenId(null);
        }
      })
      .catch((err) => {
        if (!active) return;
        setError(err.message || "Failed to load FAQs.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [selectedCategory, search]);

  return (
    <div className="cc-page-container">
      <div className="cc-page-header">
        <div>
          <span className="cc-section-tag">Knowledge Base</span>
          <h1>College FAQ Directory</h1>
          <p>
            Search verified policies across admissions, fees, exams, hostels,
            library, transportation, and scholarships.
          </p>
        </div>

        <div className="cc-search-box">
          <SearchIcon size={17} />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search FAQs (e.g., attendance, hall ticket, scholarship)..."
            aria-label="Search FAQs"
          />
        </div>
      </div>

      <div className="cc-filter-pills" role="tablist" aria-label="FAQ Categories">
        <button
          type="button"
          className={`cc-filter-pill ${selectedCategory === "All" ? "is-active" : ""}`}
          onClick={() => onSelectCategory("All")}
        >
          All Categories
        </button>
        {categories.map((cat) => (
          <button
            key={cat.name}
            type="button"
            className={`cc-filter-pill ${
              selectedCategory === cat.name ? "is-active" : ""
            }`}
            onClick={() => onSelectCategory(cat.name)}
          >
            {cat.name}
            <span className="cc-pill-count">{cat.count}</span>
          </button>
        ))}
      </div>

      {error && (
        <div className="cc-alert cc-alert-error">
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="cc-empty-state">
          <div className="cc-spinner" />
          <p>Loading college knowledge base...</p>
        </div>
      ) : faqs.length === 0 ? (
        <div className="cc-empty-state">
          <h3>No matching FAQs found</h3>
          <p>
            Try a different search keyword or ask CampusCare AI directly for
            assistance.
          </p>
          <button
            type="button"
            className="cc-btn cc-btn-primary"
            onClick={() => onAskQuestion(search || "Help with student support")}
          >
            Ask CampusCare AI
          </button>
        </div>
      ) : (
        <div className="cc-faq-list">
          {faqs.map((faq) => {
            const isOpen = openId === faq.id;
            return (
              <div key={faq.id} className={`cc-faq-item ${isOpen ? "is-open" : ""}`}>
                <button
                  type="button"
                  className="cc-faq-trigger"
                  onClick={() => setOpenId(isOpen ? null : faq.id)}
                  aria-expanded={isOpen}
                >
                  <div className="cc-faq-trigger-text">
                    <span className="cc-faq-cat">{faq.category}</span>
                    <h3>{faq.question}</h3>
                  </div>
                  <span className="cc-faq-chevron">
                    <ChevronDownIcon size={18} />
                  </span>
                </button>

                {isOpen && (
                  <div className="cc-faq-body">
                    <p>{faq.answer}</p>
                    <div className="cc-faq-meta">
                      <div>
                        {faq.office && (
                          <span>
                            <strong>Office:</strong> {faq.office}
                          </span>
                        )}
                        {faq.contact_email && (
                          <span>
                            <strong>Email:</strong> {faq.contact_email}
                          </span>
                        )}
                      </div>
                      <button
                        type="button"
                        className="cc-btn cc-btn-secondary cc-btn-sm"
                        onClick={() => onAskQuestion(faq.question)}
                      >
                        <SparkleIcon size={14} />
                        Ask AI Follow-up
                      </button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
