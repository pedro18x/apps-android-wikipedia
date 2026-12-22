set -e
# Pinned commit + SHA-256, checked on every run. The script itself fetches nimbus-fml.sh from "main", so that is pinned too.
PIN=21f8a0ac23cabe5d310bada7e6f4c1f84e85c075; SUM=bd55251e2c00d89c8370185530193a31d08ad9dc07a4ee9cf6d39addce79a679
C="$HOME/fxcache"; mkdir -p "$C"; S="$C/nimbus-bootstrap-$PIN.sh"
[ -f "$S" ] || curl --proto '=https' --tlsv1.2 -sSf -o "$S" "https://raw.githubusercontent.com/mozilla/application-services/$PIN/components/nimbus/ios/scripts/bootstrap.sh"
echo "$SUM  $S" | shasum -a 256 -c - >/dev/null
sed "s#application-services/main#application-services/$PIN#" "$S" > "$C/run.sh"
bash "$C/run.sh" --directory ./firefox-ios/bin ./firefox-ios/nimbus.fml.yaml
echo "443a72235811e6367914f80b2eacc900d55913442cb9d594930170e0e2cc5da4  firefox-ios/bin/nimbus-fml.sh" | shasum -a 256 -c - >/dev/null
npm ci --prefer-offline --no-audit --no-fund
npm run build
