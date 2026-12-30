function BrandMark({ size = 64, className = "" }) {
  return (
    <svg
      aria-label="شعار بصيرة"
      className={className}
      fill="none"
      height={Math.round(size * 0.82)}
      role="img"
      viewBox="0 0 128 104"
      width={size}
    >
      <path
        d="M13 34c0 25 16 36 49 36 29 0 46-10 46-29 0-14 4-25 12-31"
        stroke="#111110"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="8"
      />
      <circle cx="63" cy="91" r="7.2" fill="#c6aa82" />
    </svg>
  );
}

export default BrandMark;
