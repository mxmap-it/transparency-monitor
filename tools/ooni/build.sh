#!/usr/bin/env bash
# Build of an autonomous miniooni (PROBING-METHOD.md §5): official probe-cli source, offline (vendored modules),
# plus two minimal edits enabled only when VPA_PROBE_IP is set:
#   1. probe IP taken from VPA_PROBE_IP instead of STUN/Cloudflare/Ubuntu lookups;
#   2. resolver IP lookup skipped (it is already optional upstream).
#   3. oohelperd (our control) resolves with the system resolver instead of dns.google when VPA_TH_SYSTEM_DNS is set.
# Backend contacts are removed by pointing --probe-services at tools/ooni/backend.py (local).
# Everything else, measurements and failure strings included, is upstream code unchanged.
set -euo pipefail
VER="${1:-3.31.1}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
D="$ROOT/vendor/ooni/v$VER"
GO="${GO:-$HOME/opt/go/bin/go}"
SRC="$(ls -d "$D"/src/*/ | head -1)"
cd "$SRC"
f=internal/enginelocate/iplookup.go
grep -q VPA_PROBE_IP "$f" || {
  sed -i 's|^import (|import (\n\t"os"|' "$f"
  sed -i 's|^func (c ipLookupClient) LookupProbeIP(ctx context.Context) (string, error) {|&\n\tif ip := os.Getenv("VPA_PROBE_IP"); ip != "" {\n\t\treturn ip, nil\n\t}|' "$f"
}
f=internal/enginelocate/resolverlookup.go
grep -q VPA_PROBE_IP "$f" || {
  sed -i 's|^import (|import (\n\t"os"|' "$f"
  sed -i 's|^func (rlc resolverLookupClient) LookupResolverIP(ctx context.Context) (string, error) {|&\n\tif os.Getenv("VPA_PROBE_IP") != "" {\n\t\treturn "", errors.New("resolver lookup disabled")\n\t}|' "$f"
  grep -q '"errors"' "$f" || sed -i 's|^import (|import (\n\t"errors"|' "$f"
}
f=internal/oohelperd/handler.go
grep -q VPA_TH_SYSTEM_DNS "$f" || {
  grep -q '^	"os"$' "$f" || sed -i 's|^import (|import (\n\t"os"|' "$f"
  sed -i 's|^func newResolver(logger model.Logger, netx \*netxlite.Netx) model.Resolver {|&\n\tif os.Getenv("VPA_TH_SYSTEM_DNS") != "" {\n\t\treturn netx.NewStdlibResolver(logger)\n\t}|' "$f"
}
"$GO" fmt ./internal/enginelocate/ ./internal/oohelperd/ >/dev/null
CGO_ENABLED=0 GOFLAGS=-mod=vendor "$GO" build -trimpath -o "$D/miniooni-vpa" ./internal/cmd/miniooni
CGO_ENABLED=0 GOFLAGS=-mod=vendor "$GO" build -trimpath -o "$D/oohelperd-vpa" ./internal/cmd/oohelperd
sha256sum "$D/miniooni-vpa" "$D/oohelperd-vpa"
