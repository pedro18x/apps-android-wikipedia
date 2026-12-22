set -e
# Private font package. README "External contributors: Duck Sans package" says to remove it; the app falls back to the system font
# (sources guard it with #if canImport). Same edit as Xcode's "-" button. Applied to every build, clean and cached.
git submodule update --init --recursive --depth 1 -q
python3 -I - <<'P'
import json,re
X="iOS/DuckDuckGo-iOS.xcodeproj/"; f=X+"project.pbxproj"; s=open(f).read()
if "native-apps-ducksans" in s:
    s=re.sub(r'\t\t\w{24} /\* (?:XCRemoteSwiftPackageReference "native-apps-ducksans"|DuckSansFont) \*/ = \{\n.*?\n\t\t\};\n','',s,flags=re.S)
    s="".join(l for l in s.splitlines(True) if "DuckSansFont" not in l and "native-apps-ducksans" not in l)
    open(f,"w").write(s)
f=X+"project.xcworkspace/xcshareddata/swiftpm/Package.resolved"; d=json.load(open(f))
d["pins"]=[p for p in d["pins"] if p["identity"]!="native-apps-ducksans"]; d.pop("originHash",None)
json.dump(d,open(f,"w"),indent=2)
P
! grep -rqi ducksans iOS/DuckDuckGo-iOS.xcodeproj
