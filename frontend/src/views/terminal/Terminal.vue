<template>
  <div class="terminal-page">
    <div class="terminal-header">
      <div class="terminal-title">
        <el-icon><Monitor /></el-icon>
        <span class="glitch-text neon-glow-blue">SSH TERMINAL</span>
      </div>
      <div class="terminal-actions">
        <el-select
          v-model="selectedHostId"
          placeholder="选择主机..."
          size="small"
          filterable
          style="width: 220px;"
        >
          <el-option
            v-for="h in allHosts"
            :key="h.id"
            :label="`${h.hostname} (${h.ip_address})`"
            :value="h.id"
          />
        </el-select>
        <el-button class="cp-btn" size="small" :disabled="!selectedHostId" @click="addTabForHost(selectedHostId)">+ NEW TAB</el-button>
        <el-button class="cp-btn" size="small" @click="reconnectCurrent">RECONNECT</el-button>
        <el-button class="cp-btn cp-btn-pink" size="small" @click="goBack">BACK</el-button>
      </div>
    </div>

    <div class="tab-bar">
      <div
        v-for="tab in tabs"
        :key="tab.id"
        class="tab-item"
        :class="{ active: activeTabId === tab.id }"
        @click="switchTab(tab.id)"
      >
        <span class="tab-status-dot" :class="'dot-' + tab.status"></span>
        <span class="tab-label">{{ tab.label }}</span>
        <span class="tab-close" @click.stop="closeTab(tab.id)">&times;</span>
      </div>
    </div>

    <div class="terminal-status" :class="'status-' + currentTab?.status">
      {{ statusText }}
    </div>
    <div ref="terminalWrapRef" class="terminal-container">
      <div
        v-for="tab in tabs"
        :key="tab.id"
        :ref="el => { if (el) tabElMap[tab.id] = el }"
        class="terminal-pane"
        :class="{ hidden: activeTabId !== tab.id }"
      ></div>
    </div>
  </div>
</template>

<script setup>
defineOptions({ name: 'TerminalPage' })
import { ref, reactive, onMounted, onBeforeUnmount, onActivated, nextTick, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Terminal } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import { WebLinksAddon } from '@xterm/addon-web-links'
import '@xterm/xterm/css/xterm.css'
import * as Zmodem from 'zmodem.js'
import { hostApi } from '@/api/cmdb'

const route = useRoute()
const router = useRouter()
const hostId = route.params.hostId

const terminalWrapRef = ref(null)
const tabs = ref([])
const activeTabId = ref(null)
const tabElMap = reactive({})
const hostCache = reactive({})
const allHosts = ref([])
const selectedHostId = ref(null)

let tabIdCounter = 0
const terminalInstances = {}

const TERM_THEME = {
  background: '#0a0a0a',
  foreground: '#00F0FF',
  cursor: '#FF00E5',
  cursorAccent: '#000',
  selectionBackground: '#B400FF44',
  black: '#0a0a0a',
  red: '#FF00E5',
  green: '#39FF14',
  yellow: '#FFE600',
  blue: '#00F0FF',
  magenta: '#B400FF',
  cyan: '#00F0FF',
  white: '#FFFFFF',
  brightBlack: '#666',
  brightRed: '#FF66CC',
  brightGreen: '#66FF66',
  brightYellow: '#FFFF66',
  brightBlue: '#66CCFF',
  brightMagenta: '#CC66FF',
  brightCyan: '#66FFFF',
  brightWhite: '#FFFFFF',
}

const currentTab = computed(() => tabs.value.find(t => t.id === activeTabId.value))

const getTab = (id) => tabs.value.find(t => t.id === id)

const statusText = computed(() => {
  const s = currentTab.value?.status
  switch (s) {
    case 'connecting': return '[ CONNECTING... ]'
    case 'connected': return '[ CONNECTED ]'
    case 'disconnected': return '[ DISCONNECTED ]'
    case 'error': return '[ ERROR ]'
    default: return ''
  }
})

const fetchHostInfo = async (hid) => {
  if (hostCache[hid]) return hostCache[hid]
  try {
    const res = await hostApi.list({ page: 1 })
    const host = res.data.results.find(h => h.id === parseInt(hid))
    if (host) { hostCache[hid] = host; return host }
  } catch { /* ignore */ }
  return null
}

const createTab = async (hid) => {
  const id = ++tabIdCounter
  const host = await fetchHostInfo(hid)
  const label = host ? `${host.hostname}` : `Host#${hid}`
  const tab = { id, hostId: hid, label, status: 'connecting' }
  tabs.value.push(tab)
  activeTabId.value = id
  await nextTick()
  initTerminalForTab(tab)
  return tab
}

const addTabForHost = (hid) => {
  createTab(hid)
}

const fetchAllHosts = async () => {
  try {
    const res = await hostApi.all()
    allHosts.value = res.data
  } catch { /* ignore */ }
}

const switchTab = (id) => {
  activeTabId.value = id
  nextTick(() => {
    const inst = terminalInstances[id]
    if (inst?.fitAddon) inst.fitAddon.fit()
    inst?.terminal?.focus()
  })
}

const closeTab = (id) => {
  const inst = terminalInstances[id]
  if (inst) {
    if (inst.socket) inst.socket.close()
    if (inst.terminal) inst.terminal.dispose()
    delete terminalInstances[id]
  }
  delete tabElMap[id]
  const idx = tabs.value.findIndex(t => t.id === id)
  tabs.value.splice(idx, 1)
  if (activeTabId.value === id) {
    activeTabId.value = tabs.value.length ? tabs.value[Math.min(idx, tabs.value.length - 1)].id : null
    nextTick(() => {
      const inst2 = terminalInstances[activeTabId.value]
      if (inst2?.fitAddon) inst2.fitAddon.fit()
    })
  }
  if (!tabs.value.length) goBack()
}

const initTerminalForTab = (tab) => {
  const el = tabElMap[tab.id]
  if (!el) return

  const terminal = new Terminal({
    cursorBlink: true,
    cursorStyle: 'block',
    fontSize: 14,
    fontFamily: '"Fira Code", "Cascadia Code", "Consolas", monospace',
    theme: TERM_THEME,
    scrollback: 5000,
    allowProposedApi: true,
  })

  const fitAddon = new FitAddon()
  terminal.loadAddon(fitAddon)
  terminal.loadAddon(new WebLinksAddon())
  terminal.open(el)
  nextTick(() => fitAddon.fit())

  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${location.host}/ws/terminal/${tab.hostId}/`
  const socket = new WebSocket(wsUrl)
  socket.binaryType = 'arraybuffer'

  const zsentry = new Zmodem.Sentry({
    to_terminal: (octets) => {
      const bytes = new Uint8Array(octets)
      terminal.write(bytes)
    },
    sender: (octets) => {
      if (socket.readyState === WebSocket.OPEN) {
        socket.send(new Uint8Array(octets))
      }
    },
    on_detect: (detection) => {
      const zsession = detection.confirm()
      tab._zmodemBusy = true
      terminal.write('\r\n\x1b[36m[ ZMODEM 传输中... ]\x1b[0m\r\n')

      if (zsession.type === 'send') {
        handleZmodemUpload(zsession, terminal, tab)
      } else {
        handleZmodemDownload(zsession, terminal, tab)
      }
    },
    on_retract: () => {},
  })

  terminal.onData((data) => {
    if (tab._zmodemBusy) return
    if (socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ type: 'input', data }))
    }
  })

  const tabId = tab.id
  socket.onopen = () => {
    socket.send(JSON.stringify({ type: 'init', cols: terminal.cols, rows: terminal.rows }))
  }
  socket.onmessage = (event) => {
    if (event.data instanceof ArrayBuffer) {
      zsentry.consume(new Uint8Array(event.data))
    } else {
      const msg = JSON.parse(event.data)
      const t = getTab(tabId)
      if (msg.type === 'output') terminal.write(msg.data)
      else if (msg.type === 'connected' && t) t.status = 'connected'
      else if (msg.type === 'error' && t) {
        t.status = 'error'
        terminal.write(`\r\n\x1b[31m${msg.message}\x1b[0m\r\n`)
      }
    }
  }
  socket.onclose = () => {
    const t = getTab(tabId)
    if (t) t.status = 'disconnected'
    terminal.write('\r\n\x1b[33m[ 连接已断开 ]\x1b[0m\r\n')
  }
  socket.onerror = () => { const t = getTab(tabId); if (t) t.status = 'error' }

  terminalInstances[tab.id] = { terminal, fitAddon, socket, zsentry }
}

const handleZmodemDownload = async (zsession, terminal, tab) => {
  try {
    zsession.on('offer', (xfer) => {
      xfer.accept().then((payloads) => {
        const blob = new Blob(payloads)
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = xfer.get_details().name
        a.click()
        URL.revokeObjectURL(url)
      })
    })
    await zsession.start()
  } catch (e) {
    terminal.write(`\r\n\x1b[31m[ ZMODEM 下载失败: ${e.message || e} ]\x1b[0m\r\n`)
  } finally {
    tab._zmodemBusy = false
    terminal.write('\r\n\x1b[36m[ ZMODEM 传输完成 ]\x1b[0m\r\n')
  }
}

const handleZmodemUpload = async (zsession, terminal, tab) => {
  try {
    const input = document.createElement('input')
    input.type = 'file'
    input.multiple = true
    input.style.display = 'none'
    document.body.appendChild(input)

    const files = await new Promise((resolve) => {
      input.onchange = () => { resolve([...input.files]); document.body.removeChild(input) }
      input.oncancel = () => { resolve(null); document.body.removeChild(input) }
      input.click()
    })

    if (!files || !files.length) {
      zsession.close()
      tab._zmodemBusy = false
      terminal.write('\r\n\x1b[33m[ 取消上传 ]\x1b[0m\r\n')
      return
    }

    for (const file of files) {
      const buf = await new Promise((resolve) => {
        const reader = new FileReader()
        reader.onload = (e) => resolve(new Uint8Array(e.target.result))
        reader.readAsArrayBuffer(file)
      })

      const xfer = await zsession.send_offer({
        name: file.name,
        size: file.size,
        mtime: Math.floor(file.lastModified / 1000),
      })
      if (xfer) {
        const CHUNK = 1024 * 8
        for (let offset = 0; offset < buf.length; offset += CHUNK) {
          await xfer.send(buf.subarray(offset, offset + CHUNK))
        }
        await xfer.end()
        terminal.write(`\r\n\x1b[32m[ 已上传: ${file.name} ]\x1b[0m\r\n`)
      } else {
        terminal.write(`\r\n\x1b[33m[ 跳过: ${file.name} ]\x1b[0m\r\n`)
      }
    }
    await zsession.close()
  } catch (e) {
    terminal.write(`\r\n\x1b[31m[ ZMODEM 上传失败: ${e.message || e} ]\x1b[0m\r\n`)
    try { zsession.abort() } catch {}
  } finally {
    tab._zmodemBusy = false
    terminal.write('\r\n\x1b[36m[ ZMODEM 传输完成 ]\x1b[0m\r\n')
  }
}

const reconnectCurrent = () => {
  const tab = currentTab.value
  if (!tab) return
  const inst = terminalInstances[tab.id]
  if (!inst) return

  if (inst.socket) inst.socket.close()
  inst.terminal.clear()
  tab.status = 'connecting'
  tab._zmodemBusy = false

  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${location.host}/ws/terminal/${tab.hostId}/`
  const socket = new WebSocket(wsUrl)
  socket.binaryType = 'arraybuffer'

  const zsentry = new Zmodem.Sentry({
    to_terminal: (octets) => inst.terminal.write(new Uint8Array(octets)),
    sender: (octets) => {
      if (socket.readyState === WebSocket.OPEN) socket.send(new Uint8Array(octets))
    },
    on_detect: (detection) => {
      const zsession = detection.confirm()
      tab._zmodemBusy = true
      inst.terminal.write('\r\n\x1b[36m[ ZMODEM 传输中... ]\x1b[0m\r\n')
      if (zsession.type === 'send') handleZmodemUpload(zsession, inst.terminal, tab)
      else handleZmodemDownload(zsession, inst.terminal, tab)
    },
    on_retract: () => {},
  })

  const reconnTabId = tab.id
  socket.onopen = () => {
    socket.send(JSON.stringify({ type: 'init', cols: inst.terminal.cols, rows: inst.terminal.rows }))
  }
  socket.onmessage = (event) => {
    if (event.data instanceof ArrayBuffer) {
      zsentry.consume(new Uint8Array(event.data))
    } else {
      const msg = JSON.parse(event.data)
      const t = getTab(reconnTabId)
      if (msg.type === 'connected' && t) t.status = 'connected'
      else if (msg.type === 'error' && t) {
        t.status = 'error'
        inst.terminal.write(`\r\n\x1b[31m${msg.message}\x1b[0m\r\n`)
      }
    }
  }
  socket.onclose = () => {
    const t = getTab(reconnTabId)
    if (t) t.status = 'disconnected'
    inst.terminal.write('\r\n\x1b[33m[ 连接已断开 ]\x1b[0m\r\n')
  }
  socket.onerror = () => { const t = getTab(reconnTabId); if (t) t.status = 'error' }

  inst.terminal.onData((data) => {
    if (tab._zmodemBusy) return
    if (socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ type: 'input', data }))
    }
  })
  inst.socket = socket
  inst.zsentry = zsentry
}

const handleResize = () => {
  const inst = terminalInstances[activeTabId.value]
  if (inst?.fitAddon) {
    inst.fitAddon.fit()
    if (inst.socket?.readyState === WebSocket.OPEN) {
      inst.socket.send(JSON.stringify({
        type: 'resize',
        cols: inst.terminal.cols,
        rows: inst.terminal.rows,
      }))
    }
  }
}

const goBack = () => {
  router.push('/cmdb/hosts')
}

onMounted(async () => {
  window.addEventListener('resize', handleResize)
  await fetchAllHosts()
  selectedHostId.value = hostId ? parseInt(hostId) : (allHosts.value[0]?.id || null)
  if (hostId) createTab(hostId)
})

onActivated(() => {
  const newHostId = route.params.hostId
  if (newHostId && !tabs.value.some(t => t.hostId == newHostId && t.status === 'connected')) {
    createTab(newHostId)
  }
  nextTick(() => {
    const inst = terminalInstances[activeTabId.value]
    if (inst?.fitAddon) {
      inst.fitAddon.fit()
      inst.terminal?.focus()
    }
  })
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  for (const inst of Object.values(terminalInstances)) {
    if (inst.socket) inst.socket.close()
    if (inst.terminal) inst.terminal.dispose()
  }
})
</script>

<style scoped>
.terminal-page {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 120px);
}

.terminal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 10px;
  border-bottom: 2px solid rgba(0, 240, 255, 0.12);
}

.terminal-title {
  display: flex;
  align-items: center;
  gap: 12px;
  font-family: var(--cp-font-title);
  font-weight: 500;
  font-size: 20px;
  letter-spacing: 3px;
}

.terminal-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.tab-bar {
  display: flex;
  gap: 2px;
  padding: 8px 0 4px;
  overflow-x: auto;
  scrollbar-width: thin;
}

.tab-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 5px 14px;
  font-family: var(--cp-font-title);
  font-size: 12px;
  letter-spacing: 1px;
  color: #888;
  background: rgba(14, 8, 34, 0.6);
  border: 1px solid rgba(0, 240, 255, 0.1);
  border-bottom: none;
  border-radius: 8px 8px 0 0;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.2s;
}

.tab-item:hover {
  color: #ccc;
  background: rgba(0, 240, 255, 0.08);
}

.tab-item.active {
  color: #00F0FF;
  background: rgba(0, 240, 255, 0.12);
  border-color: rgba(0, 240, 255, 0.3);
  text-shadow: 0 0 8px rgba(0, 240, 255, 0.4);
}

.tab-status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}
.dot-connecting { background: #FFE600; box-shadow: 0 0 6px #FFE600; }
.dot-connected { background: #39FF14; box-shadow: 0 0 6px #39FF14; }
.dot-disconnected { background: #666; }
.dot-error { background: #FF00E5; box-shadow: 0 0 6px #FF00E5; }

.tab-close {
  font-size: 16px;
  line-height: 1;
  cursor: pointer;
  opacity: 0.4;
  transition: opacity 0.2s;
}
.tab-close:hover { opacity: 1; color: #FF00E5; }

.terminal-status {
  font-family: var(--cp-font-title);
  font-weight: 500;
  font-size: 12px;
  letter-spacing: 3px;
  padding: 4px 12px;
  text-align: center;
}

.status-connecting { color: #FFE600; text-shadow: 0 0 10px #FFE600; }
.status-connected { color: #39FF14; text-shadow: 0 0 10px #39FF14; }
.status-disconnected { color: #666; }
.status-error { color: #FF00E5; text-shadow: 0 0 10px #FF00E5; }

.terminal-container {
  flex: 1;
  position: relative;
  background: #0e0822;
  border: 1px solid rgba(0, 240, 255, 0.2);
  border-radius: var(--cp-radius-lg);
  padding: 8px;
  overflow: hidden;
}

.terminal-pane {
  position: absolute;
  inset: 8px;
}
.terminal-pane.hidden {
  visibility: hidden;
  pointer-events: none;
}
</style>
