const SHAPES = {
  pen: <path d="M4 20l1-4L16 5l3 3L8 19zM14 7l3 3" />,
  gauge: <path d="M4 17a8 8 0 1116 0M12 17l4-5M7 20h10" />,
  alert: <path d="M12 4l9 16H3zM12 10v4M12 17v.5" />,
  route: (
    <>
      <circle cx="5" cy="18" r="2" />
      <circle cx="19" cy="6" r="2" />
      <path d="M7 18h6a3 3 0 000-6h-2a3 3 0 010-6h6" />
    </>
  ),
  lock: (
    <>
      <rect x="5" y="11" width="14" height="9" rx="2" />
      <path d="M8 11V8a4 4 0 018 0v3" />
    </>
  ),
  link: <path d="M10 14l4-4M9 8l2-2a4 4 0 016 6l-2 2M15 16l-2 2a4 4 0 01-6-6l2-2" />,
};

export function Icon({ name }) {
  return (
    <svg viewBox="0 0 24 24" className="icon" aria-hidden="true">
      {SHAPES[name]}
    </svg>
  );
}
