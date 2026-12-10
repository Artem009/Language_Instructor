import { useEffect } from 'react'

// Тримає CSS-змінні --app-height і --app-top рівними видимій частині екрана (visualViewport).
// На телефоні браузер, коли відкривається клавіатура або ховається адресний рядок, зсуває
// або прокручує сторінку, і шапка чату їде вгору за екран. Екран чату закріплено (position: fixed)
// саме по цих змінних, тож шапка завжди зверху, а поле вводу над клавіатурою.
export function useVisualViewport() {
  useEffect(() => {
    const vv = window.visualViewport
    if (!vv) return
    const root = document.documentElement.style
    const update = () => {
      root.setProperty('--app-height', `${vv.height}px`)
      root.setProperty('--app-top', `${vv.offsetTop}px`)
    }
    update()
    vv.addEventListener('resize', update)
    vv.addEventListener('scroll', update)
    return () => {
      vv.removeEventListener('resize', update)
      vv.removeEventListener('scroll', update)
      root.removeProperty('--app-height')
      root.removeProperty('--app-top')
    }
  }, [])
}
