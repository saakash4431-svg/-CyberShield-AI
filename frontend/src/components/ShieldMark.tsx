import React from "react";

export function ShieldMark({ className = "h-6 w-6" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" className={className} xmlns="http://www.w3.org/2000/svg">
      <path
        d="M12 2.5L4 5.5V11C4 16.2 7.4 20.9 12 22C16.6 20.9 20 16.2 20 11V5.5L12 2.5Z"
        fill="url(#shieldGrad)"
        stroke="#3ecf9e"
        strokeWidth="0.75"
      />
      <path d="M8.5 12.2L10.8 14.5L15.7 9.3" stroke="#0a0e14" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
      <defs>
        <linearGradient id="shieldGrad" x1="4" y1="2.5" x2="20" y2="22" gradientUnits="userSpaceOnUse">
          <stop stopColor="#4fb8e0" />
          <stop offset="1" stopColor="#3ecf9e" />
        </linearGradient>
      </defs>
    </svg>
  );
}
