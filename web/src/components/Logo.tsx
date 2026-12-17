export default function Logo({ compacto = false }: { oscuro?: boolean; compacto?: boolean }) {
  return (
    <div className="logo">
      <svg width="34" height="34" viewBox="0 0 32 32" aria-hidden="true" className="logo-icono">
        <defs>
          <linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#6366f1" />
            <stop offset="1" stopColor="#8b5cf6" />
          </linearGradient>
        </defs>
        <rect width="32" height="32" rx="10" fill="url(#lg)" />
        <circle cx="16" cy="9" r="3" fill="#fff" />
        <path d="M9 14h14M16 14v6M11 26l5-6 5 6" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" fill="none" />
      </svg>
      {!compacto && (
        <span className="logo-texto">
          INCLULAB<span className="logo-ai">-AI</span>
        </span>
      )}
    </div>
  );
}
