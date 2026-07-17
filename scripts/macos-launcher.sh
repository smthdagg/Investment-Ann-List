#!/bin/sh
set -eu

# Investment-Ann-List 命令行启动器（合并版）
# 用法: ./macos-launcher.sh [project-root]
# 启动 FastAPI 后端(uvicorn :8900),需先构建前端(cd frontend && npm run build)

PROJECT_ROOT="${1:?missing project root}"
PORT=8900
URL="http://127.0.0.1:${PORT}/api/health"
LOG_FILE="${PROJECT_ROOT}/macos-launcher.log"

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:${HOME}/.local/bin"

if /usr/bin/curl -fsS --max-time 1 "$URL" >/dev/null 2>&1; then
  exit 0
fi

PYTHON_BIN="$(command -v python3 || true)"
if [ -z "$PYTHON_BIN" ]; then
  echo "Python 3 is required to run Investment-Ann-List." >&2
  exit 127
fi

# 强制 arm64 运行(避免 universal python3 在某些启动方式下走 x86_64，
# 导致 arm64 编译的 pydantic_core ImportError)
ARCH_FLAG=""
if /usr/bin/arch -arm64 /usr/bin/true >/dev/null 2>&1; then
  ARCH_FLAG="/usr/bin/arch -arm64"
fi

if [ ! -d "$PROJECT_ROOT/frontend/dist" ]; then
  echo "前端未构建，请先运行: cd frontend && npm install && npm run build" >&2
  exit 127
fi

# uvicorn 在 backend/ 目录下启动(同级模块导入)
/usr/bin/nohup $ARCH_FLAG "$PYTHON_BIN" -m uvicorn app:app --app-dir "$PROJECT_ROOT/backend" --host 127.0.0.1 --port "$PORT" >> "$LOG_FILE" 2>&1 &

for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  if /usr/bin/curl -fsS --max-time 1 "$URL" >/dev/null 2>&1; then
    exit 0
  fi
  /bin/sleep 0.25
done

echo "Investment-Ann-List server did not start. See macos-launcher.log for details." >&2
exit 1
