#!/usr/bin/env sh
set -eu

export CI=true

if [ ! -x node_modules/next/dist/bin/next ]; then
  echo "Installing web dependencies into the node_modules volume..."
  # node_modules is a mounted volume — clear contents, not the mountpoint
  find node_modules -mindepth 1 -delete 2>/dev/null || true
  pnpm install --frozen-lockfile
fi

exec pnpm dev --hostname 0.0.0.0 --port 3000
