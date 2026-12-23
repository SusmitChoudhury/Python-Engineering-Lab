import React from "react";

export function LabLogo({ className = "h-11 w-11" }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 280 280"
      className={className}
      role="img"
      aria-label="Python Engineering Lab Logo"
    >
      <rect x="24" y="24" width="236" height="236" rx="44" fill="#FF3B30" />
      <rect x="19" y="19" width="236" height="236" rx="44" fill="#38BDF8" />
      <rect
        x="14"
        y="14"
        width="236"
        height="236"
        rx="44"
        fill="#090D16"
        stroke="#FFFFFF"
        strokeWidth="6"
      />
      <rect x="30" y="28" width="90" height="26" rx="10" fill="#FFD60A" />
      <text
        x="42"
        y="46"
        fill="#090D16"
        fontFamily="ui-monospace, Consolas, monospace"
        fontSize="13"
        fontWeight="900"
      >
        LAB.OS
      </text>
      <circle cx="212" cy="41" r="10" fill="#FF3B30" fillOpacity="0.28" />
      <circle cx="212" cy="41" r="6" fill="#FF3B30" stroke="#FFFFFF" strokeWidth="2.5" />
      <g transform="translate(36, 56)">
        <path
          d="M 48 14 C 48 4, 62 0, 96 0 C 130 0, 144 6, 144 24 L 144 58 C 144 70, 134 78, 120 78 L 76 78 C 60 78, 50 88, 50 104 L 50 116 L 28 116 C 12 116, 4 104, 4 84 C 4 64, 14 54, 34 54 L 84 54 L 84 44 L 48 44 Z"
          fill="#38BDF8"
          stroke="#FFFFFF"
          strokeWidth="4"
          strokeLinejoin="round"
        />
        <circle cx="72" cy="22" r="6.5" fill="#090D16" stroke="#FFFFFF" strokeWidth="2.5" />
        <path
          d="M 144 148 C 144 158, 130 162, 96 162 C 62 162, 48 156, 48 138 L 48 104 C 48 92, 58 84, 72 84 L 116 84 C 132 84, 142 74, 142 58 L 142 46 L 164 46 C 180 46, 188 58, 188 78 C 188 98, 178 108, 158 108 L 108 108 L 108 118 L 144 118 Z"
          fill="#FFD60A"
          stroke="#FFFFFF"
          strokeWidth="4"
          strokeLinejoin="round"
        />
        <circle cx="120" cy="140" r="6.5" fill="#090D16" stroke="#FFFFFF" strokeWidth="2.5" />
        <polygon
          points="103,48 80,84 97,84 87,114 116,76 98,76"
          fill="#FF3B30"
          stroke="#FFFFFF"
          strokeWidth="3.5"
          strokeLinejoin="round"
        />
      </g>
      <rect
        x="52"
        y="222"
        width="160"
        height="30"
        rx="15"
        fill="#FFFFFF"
        stroke="#090D16"
        strokeWidth="3"
      />
      <text
        x="132"
        y="242"
        textAnchor="middle"
        fill="#090D16"
        fontFamily="ui-monospace, Consolas, monospace"
        fontSize="14"
        fontWeight="900"
      >
        &lt;PY // 372&gt;
      </text>
    </svg>
  );
}

export function GitHubMark({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="currentColor"
      className={className}
      aria-hidden="true"
    >
      <path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0 0 24 12c0-6.63-5.37-12-12-12Z" />
    </svg>
  );
}
