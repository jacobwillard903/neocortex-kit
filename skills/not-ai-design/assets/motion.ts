import { useEffect, useRef, useState } from 'react'

// True when the OS "reduce motion" setting is on. Animations key off this so
// nothing moves for people who asked for stillness.
export function useReducedMotion(): boolean {
  const [reduced, setReduced] = useState(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return false
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches
  })
  useEffect(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    const on = () => setReduced(mq.matches)
    mq.addEventListener?.('change', on)
    return () => mq.removeEventListener?.('change', on)
  }, [])
  return reduced
}

// Count a formatted value up from 0 on mount. The input can be a plain number
// or a formatted string ("7.5", "$259,664", "12 / 10"); we count the FIRST
// numeric chunk and re-stitch the rest of the string around it, preserving the
// original thousands separators / decimals / suffix.
export function useCountUp(target: string | number, duration = 850): string {
  const reduced = useReducedMotion()
  const raw = typeof target === 'number' ? String(target) : target

  // pull the first number (incl. commas + decimal) out of the string
  const match = raw.match(/-?[\d,]*\.?\d+/)
  const finalText = raw

  const [out, setOut] = useState<string>(() => {
    if (reduced || !match) return finalText
    return stitch(raw, match, 0)
  })

  const startRef = useRef<number | null>(null)
  const rafRef = useRef<number | null>(null)

  useEffect(() => {
    if (reduced || !match) {
      setOut(finalText)
      return
    }
    const numericStr = match[0].replace(/,/g, '')
    const end = parseFloat(numericStr)
    const decimals = numericStr.includes('.') ? numericStr.split('.')[1].length : 0
    const usesGrouping = match[0].includes(',')

    startRef.current = null
    const tick = (t: number) => {
      if (startRef.current === null) startRef.current = t
      const elapsed = t - startRef.current
      const p = Math.min(1, elapsed / duration)
      // easeOutCubic
      const eased = 1 - Math.pow(1 - p, 3)
      const cur = end * eased
      const curStr = cur.toLocaleString('en-US', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
        useGrouping: usesGrouping,
      })
      setOut(stitchStr(raw, match, curStr))
      if (p < 1) rafRef.current = requestAnimationFrame(tick)
      else setOut(finalText)
    }
    rafRef.current = requestAnimationFrame(tick)
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current)
    }
    // re-run when the target text changes
  }, [raw, duration, reduced]) // eslint-disable-line react-hooks/exhaustive-deps

  return out
}

// replace the matched numeric chunk with a number value (used for the 0 seed)
function stitch(raw: string, match: RegExpMatchArray, value: number): string {
  const numericStr = match[0].replace(/,/g, '')
  const decimals = numericStr.includes('.') ? numericStr.split('.')[1].length : 0
  const usesGrouping = match[0].includes(',')
  const valStr = value.toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
    useGrouping: usesGrouping,
  })
  return stitchStr(raw, match, valStr)
}

// splice a pre-formatted number string back into the original at the match index
function stitchStr(raw: string, match: RegExpMatchArray, valStr: string): string {
  const idx = match.index ?? 0
  return raw.slice(0, idx) + valStr + raw.slice(idx + match[0].length)
}
