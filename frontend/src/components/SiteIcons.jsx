function YouTubeIcon() {
  return (
    <svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true">
      <rect x="1" y="4" width="22" height="16" rx="4.5" fill="currentColor" />
      <path d="M10 9l6 3-6 3z" fill="#fff" />
    </svg>
  )
}

function BilibiliIcon() {
  return (
    <svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true">
      <path
        d="M6.2 2.8l3 2.7h5.6l3-2.7 1.3 1.4-1.5 1.3h1.4A3 3 0 0 1 22 8.5v9A3 3 0 0 1 19 20.5H5a3 3 0 0 1-3-3v-9a3 3 0 0 1 3-3h1.4L4.9 4.2z"
        fill="currentColor"
      />
      <rect x="6.6" y="10" width="2.2" height="4.4" rx="1.1" fill="#fff" />
      <rect x="15.2" y="10" width="2.2" height="4.4" rx="1.1" fill="#fff" />
    </svg>
  )
}

function ZhihuIcon() {
  return (
    <svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true">
      <rect x="2" y="2" width="20" height="20" rx="4.5" fill="currentColor" />
      <text
        x="12"
        y="13.2"
        textAnchor="middle"
        dominantBaseline="central"
        fontSize="13"
        fontWeight="700"
        fontFamily="system-ui, sans-serif"
        fill="#fff"
      >
        知
      </text>
    </svg>
  )
}

export const SITES = [
  { id: 'youtube', label: 'YouTube', color: '#FF0033', Icon: YouTubeIcon },
  { id: 'bilibili', label: 'Bilibili', color: '#00A1D6', Icon: BilibiliIcon },
  { id: 'zhihu', label: 'Zhihu', color: '#0084FF', Icon: ZhihuIcon },
]

export function SiteBadges({ active }) {
  return (
    <div className="sites">
      {SITES.map(({ id, label, color, Icon }) => {
        const isActive = id === active
        return (
          <div
            key={id}
            className={isActive ? 'site is-active' : 'site'}
            style={isActive ? { color } : undefined}
            aria-label={isActive ? `${label} (detected)` : label}
          >
            <Icon />
            <span className="site-name">{label}</span>
          </div>
        )
      })}
    </div>
  )
}
