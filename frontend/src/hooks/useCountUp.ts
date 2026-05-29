import { useState, useEffect } from 'react'

export function useCountUp(endVal: number, durationMs: number = 1500) {
  const [count, setCount] = useState<number>(0)
  const [element, setElement] = useState<HTMLElement | null>(null)
  const [triggered, setTriggered] = useState<boolean>(false)

  useEffect(() => {
    if (!element) return
    const observer = new IntersectionObserver(
      (entries) => {
        const [entry] = entries
        if (entry.isIntersecting && !triggered) {
          setTriggered(true)
        }
      },
      { threshold: 0.1 }
    )
    observer.observe(element)
    return () => observer.disconnect()
  }, [element, triggered])

  useEffect(() => {
    if (!triggered) return
    let startTimestamp: number | null = null
    const step = (timestamp: number) => {
      if (!startTimestamp) startTimestamp = timestamp
      const progress = Math.min((timestamp - startTimestamp) / durationMs, 1)
      setCount(Math.floor(progress * endVal))
      if (progress < 1) {
        window.requestAnimationFrame(step)
      } else {
        setCount(endVal)
      }
    }
    window.requestAnimationFrame(step)
  }, [triggered, endVal, durationMs])

  return { count, setRef: setElement }
}
