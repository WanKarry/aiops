import { onMounted, onBeforeUnmount } from 'vue'

const ORB_CONFIGS = [
  { size: 600, color: '0, 240, 255', alpha: 0.6 },
  { size: 500, color: '180, 0, 255', alpha: 0.55 },
  { size: 450, color: '255, 0, 229', alpha: 0.5 },
  { size: 350, color: '255, 100, 50', alpha: 0.45 },
  { size: 400, color: '120, 80, 255', alpha: 0.45 },
  { size: 300, color: '255, 200, 100', alpha: 0.35 },
]

function rand(min, max) {
  return Math.random() * (max - min) + min
}

export function useFloatingOrbs(containerRef) {
  let animId = null
  let orbs = []

  function init(container) {
    const layer = document.createElement('div')
    Object.assign(layer.style, {
      position: 'absolute',
      inset: '0',
      pointerEvents: 'none',
      zIndex: '0',
      overflow: 'hidden',
    })
    container.prepend(layer)

    const rect = layer.getBoundingClientRect()
    const W = rect.width
    const H = rect.height

    orbs = ORB_CONFIGS.map(cfg => {
      const el = document.createElement('div')
      const s = cfg.size
      Object.assign(el.style, {
        position: 'absolute',
        width: s + 'px',
        height: s + 'px',
        borderRadius: '50%',
        background: `radial-gradient(circle, rgba(${cfg.color}, ${cfg.alpha}) 0%, transparent 70%)`,
        filter: 'blur(80px)',
        opacity: '0.5',
        willChange: 'transform',
        pointerEvents: 'none',
      })
      layer.appendChild(el)

      const speed = rand(0.3, 0.9)
      const angle = rand(0, Math.PI * 2)
      return {
        el,
        x: rand(0, W - s),
        y: rand(0, H - s),
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed,
        size: s,
        turnTimer: rand(2000, 6000),
        turnAccum: 0,
        layer,
      }
    })
  }

  let lastTime = 0

  function tick(time) {
    if (!lastTime) lastTime = time
    const dt = Math.min(time - lastTime, 50)
    lastTime = time

    const layer = orbs[0]?.layer
    if (!layer) { animId = requestAnimationFrame(tick); return }
    const rect = layer.getBoundingClientRect()
    const W = rect.width
    const H = rect.height

    for (const orb of orbs) {
      orb.turnAccum += dt
      if (orb.turnAccum >= orb.turnTimer) {
        orb.turnAccum = 0
        orb.turnTimer = rand(2000, 6000)
        const angle = rand(-Math.PI / 3, Math.PI / 3)
        const cos = Math.cos(angle)
        const sin = Math.sin(angle)
        const nvx = orb.vx * cos - orb.vy * sin
        const nvy = orb.vx * sin + orb.vy * cos
        const newSpeed = rand(0.3, 0.9)
        const mag = Math.sqrt(nvx * nvx + nvy * nvy) || 1
        orb.vx = (nvx / mag) * newSpeed
        orb.vy = (nvy / mag) * newSpeed
      }

      orb.x += orb.vx * dt * 0.06
      orb.y += orb.vy * dt * 0.06

      const minX = -orb.size * 0.5
      const maxX = W - orb.size * 0.5
      const minY = -orb.size * 0.5
      const maxY = H - orb.size * 0.5

      if (orb.x < minX) { orb.x = minX; orb.vx = Math.abs(orb.vx) }
      if (orb.x > maxX) { orb.x = maxX; orb.vx = -Math.abs(orb.vx) }
      if (orb.y < minY) { orb.y = minY; orb.vy = Math.abs(orb.vy) }
      if (orb.y > maxY) { orb.y = maxY; orb.vy = -Math.abs(orb.vy) }

      orb.el.style.transform = `translate(${orb.x}px, ${orb.y}px)`
    }

    animId = requestAnimationFrame(tick)
  }

  onMounted(() => {
    const container = containerRef.value?.$el || containerRef.value
    if (!container) return
    init(container)
    animId = requestAnimationFrame(tick)
  })

  onBeforeUnmount(() => {
    if (animId) cancelAnimationFrame(animId)
    orbs.forEach(o => o.el.remove())
    if (orbs[0]?.layer) orbs[0].layer.remove()
    orbs = []
  })
}
