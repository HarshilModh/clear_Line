// The product's mark (web/src/Logo.tsx): two halves that fit along one clear line.
// Here each half can be moved and drawn.

export const HALF_TOP = "M7 20V12a5 5 0 0 1 5-5h12z";
export const HALF_BOTTOM = "M25 12v8a5 5 0 0 1-5 5H8z";

export default function Logo({ size, apart = 0, drawn = 1, filled = 1, tile = 1 }: {
  size: number;
  apart?: number;
  drawn?: number;
  filled?: number;
  tile?: number;
}) {
  const half = (path: string, away: number) => (
    <path
      d={path}
      transform={`translate(${away * apart * -7} ${away * apart * -9})`}
      fill="#06231a" fillOpacity={filled}
      stroke="#06231a" strokeWidth={0.5} pathLength={1}
      strokeDasharray={1} strokeDashoffset={1 - drawn}
    />
  );
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" style={{ overflow: "visible" }}>
      <defs>
        <linearGradient id="video-tile" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#6ff0bd" />
          <stop offset="1" stopColor="#12b886" />
        </linearGradient>
      </defs>
      <rect width="32" height="32" rx="9" fill="url(#video-tile)" opacity={tile} />
      {half(HALF_TOP, 1)}
      {half(HALF_BOTTOM, -1)}
    </svg>
  );
}

export function Wordmark({ size }: { size: number }) {
  return (
    <span style={{ fontSize: size, fontWeight: 750, letterSpacing: "-0.035em", color: "#0d1714" }}>
      clear<span style={{ color: "#0fa675" }}>_</span>Line
    </span>
  );
}
