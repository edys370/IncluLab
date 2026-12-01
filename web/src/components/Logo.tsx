export default function Logo({ oscuro = false }: { oscuro?: boolean }) {
  return (
    <div className={`logo ${oscuro ? "logo-oscuro" : ""}`}>
      <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="8" fill="#14b8a6" />
        <circle cx="16" cy="9" r="3" fill="#fff" />
        <path d="M9 14h14M16 14v6M11 26l5-6 5 6" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
      </svg>
      <span>
        INCLULAB<span className="logo-ai">-AI</span>
      </span>
    </div>
  );
}
