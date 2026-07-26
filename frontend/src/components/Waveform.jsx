import { useMemo } from 'react'

const BAR_COUNT = 42

function heightsFrom(seed) {
  let h = 0
  for (let i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) | 0
  const heights = []
  for (let i = 0; i < BAR_COUNT; i++) {
    h = (h * 1103515245 + 12345) & 0x7fffffff
    heights.push(0.22 + ((h % 1000) / 1000) * 0.78)
  }
  return heights
}

/**
 * The progress readout: a waveform of bars that fills left to right.
 * state: 'active' | 'indeterminate' | 'done' | 'failed'
 * progress: 0..1 (used for 'active' and 'failed')
 */
export default function Waveform({ seed, state, progress = 0 }) {
  const heights = useMemo(() => heightsFrom(seed), [seed])
  const filled =
    state === 'done'
      ? BAR_COUNT
      : state === 'indeterminate'
        ? BAR_COUNT
        : Math.round(BAR_COUNT * Math.min(progress, 1))

  return (
    <div className={`wave wave--${state}`} role="presentation">
      {heights.map((h, i) => (
        <span
          key={i}
          className={i < filled ? 'wave-bar is-filled' : 'wave-bar'}
          style={{
            height: `${Math.round(h * 100)}%`,
            animationDelay:
              state === 'indeterminate' ? `${i * 45}ms` : undefined,
          }}
        />
      ))}
    </div>
  )
}
