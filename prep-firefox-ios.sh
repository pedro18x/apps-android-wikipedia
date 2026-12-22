set -e
# Pinned commit + SHA-256, checked on every run. The script itself fetches nimbus-fml.sh from "main", so that is pinned too.
PIN=ecef2d4444b3c2309e41bdc48e2c21b1e39c53b8; SUM=bd55251e2c00d89c8370185530193a31d08ad9dc07a4ee9cf6d39addce79a679
C="$HOME/fxcache"; mkdir -p "$C"; S="$C/nimbus-bootstrap-$PIN.sh"
[ -f "$S" ] || curl --proto '=https' --tlsv1.2 -sSf -o "$S" "https://raw.githubusercontent.com/mozilla/application-services/$PIN/components/nimbus/ios/scripts/bootstrap.sh"
echo "$SUM  $S" | shasum -a 256 -c - >/dev/null
sed "s#application-services/main#application-services/$PIN#" "$S" > "$C/run.sh"
bash "$C/run.sh" --directory ./firefox-ios/bin ./firefox-ios/nimbus.fml.yaml
npm ci --prefer-offline --no-audit --no-fund
npm run build
