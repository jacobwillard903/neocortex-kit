/**
 * not-ai-design tokens — the `house` preset (default).
 * Merge `theme.extend` into your tailwind.config. For a client build, resample
 * ink/brand/steel from their logo and keep the rest. See presets/house.md.
 */
export const naiTheme = {
  extend: {
    colors: {
      // primary navy — sidebar, headers, dark bands, primary buttons, key series.
      // ink-900 is the brand navy; ink-400 is the focus-ring color.
      ink: {
        950: '#131e33', 900: '#1d2e4e', 800: '#26395e', 700: '#324a73',
        600: '#3f5a86', 500: '#5570a0', 400: '#8194b8', 300: '#aab8d2',
        200: '#cdd6e6', 100: '#e6ebf3', 50: '#f2f5f9',
      },
      // interactive accent — active nav, links, accent buttons, the one key series.
      // accent hex = brand-600.
      brand: {
        50: '#eef1f7', 100: '#d7deec', 200: '#b3c0d9', 300: '#8499be',
        400: '#5a73a0', 500: '#3d5687', 600: '#2f456e', 700: '#283a5c',
        800: '#22314c', 900: '#1d2e4e',
      },
      // secondary — muted text, extra chart series.
      steel: {
        50: '#f2f3f6', 100: '#e2e4ea', 200: '#c7cbd6', 300: '#a3a9bb',
        400: '#838ba0', 500: '#6d778c', 600: '#586073', 700: '#474d5d',
      },
      // neutrals come from Tailwind's built-in `slate`; semantics from built-in
      // emerald / amber / rose, used sparingly and only semantically.
    },
    fontFamily: {
      // IBM Plex reads editorial/financial vs the default-Inter "AI" look.
      sans: ['"IBM Plex Sans"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      display: ['"IBM Plex Sans"', 'system-ui', 'sans-serif'],
      mono: ['"IBM Plex Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
    },
    // hairline-first depth: cards lean on the 1px border; shadows are barely-there
    // and reserved for hover (lift) / overlays (pop).
    boxShadow: {
      card: '0 1px 2px rgba(16,24,40,.04)',
      lift: '0 2px 4px rgba(16,24,40,.06), 0 1px 2px rgba(16,24,40,.04)',
      pop: '0 4px 12px rgba(16,24,40,.10), 0 1px 3px rgba(16,24,40,.06)',
    },
    // one radius family; nothing rounder than 0.75rem.
    borderRadius: {
      lg: '0.5rem', xl: '0.625rem', '2xl': '0.625rem', '3xl': '0.75rem',
    },
  },
}

// usage in tailwind.config.js:
//   import { naiTheme } from './not-ai-design/tailwind.tokens.js'
//   export default { content: [...], theme: naiTheme, plugins: [] }

// The muted chart series ramp (not a Tailwind token — import in chart code).
// Assign per-entity colors in order; the single key series uses the accent #2f456e.
export const SERIES = [
  '#1d2e4e', '#3d5687', '#4e7a8a', '#6d778c', '#7d6c8f', '#5b8a72',
  '#8a7250', '#9c6b6b', '#4a5a73', '#5f8a99', '#a0894a',
]
export const ACCENT_HEX = '#2f456e'
