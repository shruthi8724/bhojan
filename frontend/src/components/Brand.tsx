import React from "react";

export const BhojanLogo: React.FC<{ darkBg?: boolean; size?: "sm" | "md" | "lg" }> = ({
  darkBg = false,
  size = "md",
}) => {
  const iconSize = size === "sm" ? 28 : size === "lg" ? 42 : 34;
  const titleSize = size === "sm" ? 18 : size === "lg" ? 28 : 21;
  return (
    <div style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
      <svg
        width={iconSize}
        height={iconSize}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-label="BHOJAN Emblem"
      >
        <rect
          x="2"
          y="2"
          width="36"
          height="36"
          rx="10"
          fill={darkBg ? "#1F513B" : "#102A1F"}
          stroke="#C85A32"
          strokeWidth="1.5"
        />
        {/* Geometric vessel + twin intelligence nodes */}
        <path
          d="M10 21C10 26.5228 14.4772 31 20 31C25.5228 31 30 26.5228 30 21H10Z"
          fill="#FAF7F0"
        />
        <path
          d="M14 17C14 14 17 12.5 20 9C23 12.5 26 14 26 17"
          stroke="#C85A32"
          strokeWidth="2.2"
          strokeLinecap="round"
        />
        <circle cx="20" cy="17" r="2.2" fill="#7D9B84" />
        <circle cx="13.5" cy="14" r="1.5" fill="#FAF7F0" opacity="0.85" />
        <circle cx="26.5" cy="14" r="1.5" fill="#FAF7F0" opacity="0.85" />
      </svg>
      <div>
        <div
          className="brand-serif"
          style={{
            fontSize: titleSize,
            lineHeight: 1.05,
            fontWeight: 700,
            color: darkBg ? "#FAF7F0" : "#102A1F",
            letterSpacing: "0.03em",
          }}
        >
          BHOJAN
        </div>
        <div
          style={{
            fontSize: 10,
            letterSpacing: "0.09em",
            textTransform: "uppercase",
            color: darkBg ? "#9BB5A4" : "#52635A",
            fontWeight: 600,
          }}
        >
          Powered by AMMU
        </div>
      </div>
    </div>
  );
};

export const AmmuAvatar: React.FC<{ size?: number }> = ({ size = 36 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 40 40"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    aria-label="AMMU Assistant Avatar"
    style={{ flexShrink: 0 }}
  >
    <circle cx="20" cy="20" r="19" fill="#C85A32" stroke="#FAF7F0" strokeWidth="1.5" />
    <circle cx="20" cy="20" r="14" fill="#FAF7F0" opacity="0.14" />
    <path
      d="M13 24C14.8 27.2 25.2 27.2 27 24"
      stroke="#FAF7F0"
      strokeWidth="2.2"
      strokeLinecap="round"
    />
    <circle cx="15" cy="17" r="2" fill="#FAF7F0" />
    <circle cx="25" cy="17" r="2" fill="#FAF7F0" />
    <circle cx="20" cy="12" r="2.2" fill="#FDF3E1" />
  </svg>
);
