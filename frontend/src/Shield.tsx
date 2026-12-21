export function Shield({ active = false }: { active?: boolean }) {
  return (
    <div aria-hidden className={"hero " + (active ? "scanning" : "")}>
      <div className="orbits">
        {[1, 2, 3, 4].map((n) => (
          <i key={n}>
            <b />
            <b />
          </i>
        ))}
      </div>
      <svg className="shield" viewBox="0 0 200 210" fill="none">
        <defs>
          <path
            id="shape"
            d="M95 11Q100 9 105 11L174 38Q181 41 181 49L180 100Q179 157 107 197Q100 201 93 197Q21 157 20 100L19 49Q19 41 26 38Z"
          />
          <linearGradient id="rim" x1="12%" x2="90%" y2="6%" gradientUnits="objectBoundingBox" y1="96%">
            {["#6f6054", "#e9dbca", "#9a8774", "#fff8ec", "#c8b6a4", "#887462", "#f4e9d8"].map((c, i) => (
              <stop key={i} offset={i / 6} stopColor={c} />
            ))}
          </linearGradient>
          <linearGradient id="face" x2=".9" y2=".6">
            {["#e5d9ca", "#fff9ef", "#d9cbb9", "#b09d89", "#88735e"].map((c, i) => (
              <stop key={i} offset={i / 4} stopColor={c} />
            ))}
          </linearGradient>
          <linearGradient id="fold" x2=".24" y2="1">
            <stop stopColor="#e7dbca" />
            <stop offset=".54" stopColor="#b9a590" />
            <stop offset="1" stopColor="#76624f" />
          </linearGradient>
          <linearGradient id="letter" x2=".58" y2="1">
            <stop stopColor="#fff" />
            <stop offset=".7" stopColor="#f5ecdf" />
            <stop offset="1" stopColor="#d0bfa9" />
          </linearGradient>
          <filter id="grain">
            <feTurbulence baseFrequency=".89" numOctaves="3" stitchTiles="stitch" />
          </filter>
          <clipPath id="cut">
            <use href="#shape" />
          </clipPath>
          <path id="I" d="M71 64H129V72L110 77V122L126 127V134H74V127L90 122V77L71 72Z" />
        </defs>
        <use href="#shape" fill="url(#rim)" transform="translate(1 4)" stroke="#907e6a" />
        <use href="#shape" stroke="#fff8ea" strokeWidth="1.6" fill="url(#rim)" />
        <g transform="translate(6 6) scale(.94)">
          <use href="#shape" fill="url(#face)" />
          <g clipPath="url(#cut)">
            <path fill="url(#fold)" d="M100 0 193 35V200H100Z" />
            <path d="M100 12V198" stroke="#fff" opacity=".36" />
            <path filter="url(#grain)" opacity=".115" d="M0 0H200V210H0Z" />
          </g>
          <use href="#shape" stroke="url(#letter)" strokeWidth="2" />
          <use href="#shape" transform="translate(5 5) scale(.95)" stroke="#80654e" opacity=".45" />
          <use href="#shape" transform="translate(6 6) scale(.94)" stroke="#fff" opacity=".65" />
        </g>
        <use
          href="#I"
          transform="translate(1 3)"
          fill="#88725d"
          style={{ filter: "drop-shadow(2px 4px 4px #51371f55)" }}
        />
        <use href="#I" stroke="white" fill="url(#letter)" />
      </svg>
    </div>
  );
}
