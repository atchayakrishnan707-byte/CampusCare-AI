import React from "react";

const OFFICES = [
  {
    name: "Office of Admissions",
    location: "Block A, Ground Floor",
    email: "admissions@campuscare.edu",
    hours: "Mon - Fri, 9:00 AM - 5:00 PM",
    scope: "UG/PG admissions, document verification, lateral entry & refunds.",
  },
  {
    name: "Student Accounts & Finance",
    location: "Admin Block, Room 108",
    email: "accounts@campuscare.edu",
    hours: "Mon - Fri, 9:30 AM - 4:30 PM",
    scope: "Tuition payments, installment plans, fee receipts & loan letters.",
  },
  {
    name: "Controller of Examinations",
    location: "Exam Cell, Block B-201",
    email: "exams@campuscare.edu",
    hours: "Mon - Sat, 9:00 AM - 5:00 PM",
    scope: "Exam timetables, hall tickets, results, revaluation & backlogs.",
  },
  {
    name: "Dean of Academics",
    location: "Admin Block, Room 202",
    email: "academics@campuscare.edu",
    hours: "Mon - Fri, 9:00 AM - 5:00 PM",
    scope: "Attendance policy, CGPA/SGPA rules, electives & academic integrity.",
  },
  {
    name: "Hostel & Mess Administration",
    location: "Hostel Block H1",
    email: "hostel@campuscare.edu",
    hours: "24/7 Warden Desk",
    scope: "Room allotment, curfew & e-Gate pass, dining & room maintenance.",
  },
  {
    name: "Scholarships & Financial Aid",
    location: "Admin Block, Room 112",
    email: "scholarships@campuscare.edu",
    hours: "Mon - Fri, 10:00 AM - 4:30 PM",
    scope: "Merit waivers, means-cum-merit aid, NSP & sports concessions.",
  },
];

export default function SupportDirectory({ health, sessionCount, onOpenChat }) {
  return (
    <div className="cc-page-container">
      <div className="cc-page-header">
        <div>
          <span className="cc-section-tag">Student Dashboard</span>
          <h1>System Status &amp; Support Directory</h1>
          <p>
            Live RAG diagnostics and direct contact information for campus
            administrative offices.
          </p>
        </div>
        <button
          type="button"
          className="cc-btn cc-btn-primary"
          onClick={onOpenChat}
        >
          Ask CampusCare AI
        </button>
      </div>

      <div className="cc-stats-grid">
        <div className="cc-card cc-stat-card">
          <span className="cc-stat-label">Knowledge Base</span>
          <strong>{health?.faq_count ?? "—"} FAQs</strong>
          <small>Structured college policy records</small>
        </div>
        <div className="cc-card cc-stat-card">
          <span className="cc-stat-label">Vector Index</span>
          <strong>{health?.embeddings_ready ? "Indexed" : "Pending"}</strong>
          <small>{health?.embedding_model || "gemini-embedding-001"}</small>
        </div>
        <div className="cc-card cc-stat-card">
          <span className="cc-stat-label">Similarity Threshold</span>
          <strong>{health?.similarity_threshold ?? 0.52}</strong>
          <small>Cosine similarity cutoff</small>
        </div>
        <div className="cc-card cc-stat-card">
          <span className="cc-stat-label">Saved Conversations</span>
          <strong>{sessionCount}</strong>
          <small>Persisted in SQLite</small>
        </div>
      </div>

      <div className="cc-grid-3">
        {OFFICES.map((office) => (
          <div key={office.name} className="cc-card cc-office-card">
            <h3>{office.name}</h3>
            <p className="cc-office-scope">{office.scope}</p>
            <div className="cc-office-details">
              <div>
                <strong>Location:</strong> {office.location}
              </div>
              <div>
                <strong>Hours:</strong> {office.hours}
              </div>
              <div>
                <strong>Email:</strong>{" "}
                <a href={`mailto:${office.email}`}>{office.email}</a>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
