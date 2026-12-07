// Two halves, a payment and its invoice, that fit exactly along one clear line.

export default function Logo({ size = 34 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <defs>
        <linearGradient id="logo-tile" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#6ff0bd" />
          <stop offset="1" stopColor="#12b886" />
        </linearGradient>
      </defs>
      <rect width="32" height="32" rx="9" fill="url(#logo-tile)" />
      <path d="M7 20V12a5 5 0 0 1 5-5h12z" fill="#06231a" />
      <path d="M25 12v8a5 5 0 0 1-5 5H8z" fill="#06231a" />
    </svg>
  );
}
