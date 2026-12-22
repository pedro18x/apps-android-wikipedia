set -e
mkdir -p "$HOME/fxcache"; [ -f "$HOME/fxcache/nimbus-bootstrap.sh" ] || curl --proto '=https' --tlsv1.2 -sSf -o "$HOME/fxcache/nimbus-bootstrap.sh" https://raw.githubusercontent.com/mozilla/application-services/main/components/nimbus/ios/scripts/bootstrap.sh
bash "$HOME/fxcache/nimbus-bootstrap.sh" --directory ./firefox-ios/bin ./firefox-ios/nimbus.fml.yaml
npm ci --prefer-offline --no-audit --no-fund || npm install --no-audit --no-fund
npm run build
