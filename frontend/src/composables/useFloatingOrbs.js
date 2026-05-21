import { onMounted, onBeforeUnmount } from 'vue'

const ORB_CONFIGS = [
  { size: 600, color: '0, 240, 255', alpha: 0.8 },
  { size: 500, color: '180, 0, 255', alpha: 0.75 },
  { size: 450, color: '255, 0, 229', alpha: 0.7 },
  { size: 350, color: '255, 100, 50', alpha: 0.65 },
  { size: 400, color: '120, 80, 255', alpha: 0.65 },
  { size: 300, color: '255, 200, 100', alpha: 0.55 },
]

function rand(min, max) {
  return Math.random() * (max - min) + min
}

// Singleton: one shared orb layer across all pages (login + main layout)
let _layer = null
let _orbs = []
let _animId = null
let _refCount = 0

function _initLayer() {
  if (_layer) return
  const layer = document.createElement('div')
  Object.assign(layer.style, {
    position: 'fixed',
    top: '0',
    left: '0',
    width: '100vw',
    height: '100vh',
    pointerEvents: 'none',
    zIndex: '0',
    overflow: 'hidden',
  })
  document.body.appendChild(layer)
  _layer = layer

  const W = window.innerWidth
  const H = window.innerHeight

  _orbs = ORB_CONFIGS.map(cfg => {
    const el = document.createElement('div')
    const s = cfg.size
    Object.assign(el.style, {
      position: 'absolute',
      width: s + 'px',
      height: s + 'px',
      borderRadius: '50%',
      background: `radial-gradient(circle, rgba(${cfg.color}, ${cfg.alpha}) 0%, transparent 70%)`,
      filter: 'blur(80px)',
      opacity: '0.6',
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
    }
  })
}

let _lastTime = 0

function _tick(time) {
  if (!_lastTime) _lastTime = time
  const dt = Math.min(time - _lastTime, 50)
  _lastTime = time

  const W = window.innerWidth
  const H = window.innerHeight

  for (const orb of _orbs) {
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

  _animId = requestAnimationFrame(_tick)
}

export function useFloatingOrbs(/* containerRef unused, kept for API compat */) {
  onMounted(() => {
    _refCount++
    if (_refCount === 1) {
      _initLayer()
      _animId = requestAnimationFrame(_tick)
    }
  })

  onBeforeUnmount(() => {
    _refCount--
    if (_refCount <= 0) {
      if (_animId) cancelAnimationFrame(_animId)
      _orbs.forEach(o => o.el.remove())
      if (_layer) { _layer.remove(); _layer = null }
      _orbs = []
      _animId = null
      _lastTime = 0
      _refCount = 0
    }
  })
}
