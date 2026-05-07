#!/bin/bash
# ============================================================
#  AIOps Platform 启动脚本
#  用法:
#    ./start.sh          启动前后端
#    ./start.sh stop     停止所有服务
#    ./start.sh restart  重启所有服务
#    ./start.sh status   查看服务状态
# ============================================================

PROJECT_DIR="/opt/aiops"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"
VENV="$BACKEND_DIR/venv/bin"
BACKEND_PID="$PROJECT_DIR/.backend.pid"
FRONTEND_PID="$PROJECT_DIR/.frontend.pid"
BACKEND_LOG="$PROJECT_DIR/backend.log"
FRONTEND_LOG="$PROJECT_DIR/frontend.log"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

log()  { echo -e "${CYAN}[AIOps]${NC} $1"; }
ok()   { echo -e "${GREEN}[  OK ]${NC} $1"; }
warn() { echo -e "${YELLOW}[ WARN]${NC} $1"; }
err()  { echo -e "${RED}[ERROR]${NC} $1"; }

is_running() {
    [ -f "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null
}

do_stop() {
    log "正在停止服务..."
    if is_running "$BACKEND_PID"; then
        kill "$(cat "$BACKEND_PID")" 2>/dev/null
        rm -f "$BACKEND_PID"
        ok "后端已停止"
    else
        warn "后端未在运行"
    fi
    if is_running "$FRONTEND_PID"; then
        kill "$(cat "$FRONTEND_PID")" 2>/dev/null
        rm -f "$FRONTEND_PID"
        ok "前端已停止"
    else
        warn "前端未在运行"
    fi
}

do_start() {
    log "========== AIOps Platform 启动 =========="

    # ---------- 后端 ----------
    if is_running "$BACKEND_PID"; then
        warn "后端已在运行 (PID $(cat "$BACKEND_PID"))"
    else
        log "正在启动后端 (Django/Daphne :8000)..."
        cd "$BACKEND_DIR" || exit 1

        # 自动执行迁移
        "$VENV/python" manage.py migrate --noinput >> "$BACKEND_LOG" 2>&1

        nohup "$VENV/python" manage.py runserver 0.0.0.0:8000 >> "$BACKEND_LOG" 2>&1 &
        echo $! > "$BACKEND_PID"
        sleep 2

        if is_running "$BACKEND_PID"; then
            ok "后端已启动 (PID $(cat "$BACKEND_PID"))  ->  http://0.0.0.0:8000"
        else
            err "后端启动失败，请查看日志: $BACKEND_LOG"
            rm -f "$BACKEND_PID"
        fi
    fi

    # ---------- 前端 ----------
    if is_running "$FRONTEND_PID"; then
        warn "前端已在运行 (PID $(cat "$FRONTEND_PID"))"
    else
        log "正在启动前端 (Vite :8080)..."
        cd "$FRONTEND_DIR" || exit 1

        nohup npx vite --port 8080 --host 0.0.0.0 >> "$FRONTEND_LOG" 2>&1 &
        echo $! > "$FRONTEND_PID"
        sleep 3

        if is_running "$FRONTEND_PID"; then
            ok "前端已启动 (PID $(cat "$FRONTEND_PID"))  ->  http://0.0.0.0:8080"
        else
            err "前端启动失败，请查看日志: $FRONTEND_LOG"
            rm -f "$FRONTEND_PID"
        fi
    fi

    echo ""
    log "========== 启动完成 =========="
    log "后端日志: $BACKEND_LOG"
    log "前端日志: $FRONTEND_LOG"
}

do_status() {
    echo ""
    if is_running "$BACKEND_PID"; then
        ok "后端运行中  PID=$(cat "$BACKEND_PID")  http://0.0.0.0:8000"
    else
        err "后端未运行"
    fi
    if is_running "$FRONTEND_PID"; then
        ok "前端运行中  PID=$(cat "$FRONTEND_PID")  http://0.0.0.0:8080"
    else
        err "前端未运行"
    fi
    echo ""
}

case "${1:-start}" in
    start)   do_start  ;;
    stop)    do_stop   ;;
    restart) do_stop; sleep 1; do_start ;;
    status)  do_status ;;
    *)
        echo "用法: $0 {start|stop|restart|status}"
        exit 1
        ;;
esac
