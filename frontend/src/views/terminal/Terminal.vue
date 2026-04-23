<template>
  <div class="terminal-page">
    <div class="terminal-header">
      <div class="terminal-title">
        <el-icon><Monitor /></el-icon>
        <span class="glitch-text neon-glow-blue">SSH TERMINAL</span>
        <span v-if="hostInfo" class="host-info neon-glow-pink">
          // {{ hostInfo.hostname }} ({{ hostInfo.ip_address }})
        </span>
      </div>
      <div class="terminal-actions">
        <el-button class="cp-btn" size="small" @click="reconnect">RECONNECT</el-button>
        <el-button class="cp-btn cp-btn-pink" size="small" @click="goBack">BACK</el-button>
      </div>
    </div>
    <div class="terminal-status" :class="statusClass">
      {{ statusText }}
    </div>
    <div ref="terminalRef" class="terminal-container"></div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, nextTick, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Terminal } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import { WebLinksAddon } from '@xterm/addon-web-links'
import '@xterm/xterm/css/xterm.css'
import { getHosts } from '@/api/cmdb'

const route = useRoute()
const router = useRouter()
const hostId = route.params.hostId
const terminalRef = ref(null)
const hostInfo = ref(null)
const connectionStatus = ref('connecting')

let terminal = null
let fitAddon = null
let socket = null

const statusText = computed(() => {
  switch (connectionStatus.value) {
    case 'connecting': return '[ CONNECTING... ]'
    case 'connected': return '[ CONNECTED ]'
    case 'disconnected': return '[ DISCONNECTED ]'
    case 'error': return '[ ERROR ]'
    default: return ''
  }
})

const statusClass = computed(() => `status-${connectionStatus.value}`)

const fetchHostInfo = async () => {
  try {
    const res = await getHosts({ page: 1 })
    const host = res.data.results.find(h => h.id === parseInt(hostId))
    if (host) hostInfo.value = host
  } catch {
    // ignore
  }
}

const initTerminal = () => {
  terminal = new Terminal({
    cursorBlink: true,
    cursorStyle: 'block',
    fontSize: 14,
    fontFamily: '"Fira Code", "Cascadia Code", "Consolas", monospace',
    theme: {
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
    },
    scrollback: 5000,
    allowProposedApi: true,
  })

  fitAddon = new FitAddon()
  terminal.loadAddon(fitAddon)
  terminal.loadAddon(new WebLinksAddon())
  terminal.open(terminalRef.value)

  nextTick(() => {
    fitAddon.fit()
  })

  terminal.onData((data) => {
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ type: 'input', data }))
    }
  })

  window.addEventListener('resize', handleResize)

  connectWebSocket()
}

const handleResize = () => {
  if (fitAddon) {
    fitAddon.fit()
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({
        type: 'resize',
        cols: terminal.cols,
        rows: terminal.rows,
      }))
    }
  }
}

const connectWebSocket = () => {
  connectionStatus.value = 'connecting'
  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${location.host}/ws/terminal/${hostId}/`
  socket = new WebSocket(wsUrl)

  socket.onopen = () => {
    socket.send(JSON.stringify({
      type: 'init',
      cols: terminal.cols,
      rows: terminal.rows,
    }))
  }

  socket.onmessage = (event) => {
    const data = JSON.parse(event.data)
    if (data.type === 'output') {
      terminal.write(data.data)
    } else if (data.type === 'connected') {
      connectionStatus.value = 'connected'
    } else if (data.type === 'error') {
      connectionStatus.value = 'error'
      terminal.write(`\r\n\x1b[31m${data.message}\x1b[0m\r\n`)
    }
  }

  socket.onclose = () => {
    connectionStatus.value = 'disconnected'
    terminal.write('\r\n\x1b[33m[ 连接已断开 ]\x1b[0m\r\n')
  }

  socket.onerror = () => {
    connectionStatus.value = 'error'
  }
}

const reconnect = () => {
  if (socket) socket.close()
  if (terminal) terminal.clear()
  connectWebSocket()
}

const goBack = () => {
  router.push('/cmdb/hosts')
}

onMounted(() => {
  fetchHostInfo()
  nextTick(initTerminal)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  if (socket) socket.close()
  if (terminal) terminal.dispose()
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
  padding-bottom: 15px;
  border-bottom: 2px solid rgba(0, 240, 255, 0.12);
  margin-bottom: 10px;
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

.host-info {
  font-size: 14px;
  letter-spacing: 1px;
}

.terminal-actions {
  display: flex;
  gap: 8px;
}

.terminal-status {
  font-family: var(--cp-font-title);
  font-weight: 500;
  font-size: 12px;
  letter-spacing: 3px;
  padding: 6px 12px;
  margin-bottom: 10px;
  text-align: center;
}

.status-connecting { color: #FFE600; text-shadow: 0 0 10px #FFE600; }
.status-connected { color: #39FF14; text-shadow: 0 0 10px #39FF14; }
.status-disconnected { color: #666; }
.status-error { color: #FF00E5; text-shadow: 0 0 10px #FF00E5; }

.terminal-container {
  flex: 1;
  background: #0e0822;
  border: 1px solid rgba(0, 240, 255, 0.2);
  border-radius: var(--cp-radius-lg);
  padding: 8px;
  overflow: hidden;
}
</style>
