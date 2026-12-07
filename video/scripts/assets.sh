#!/bin/sh
# Copy the Mac's own fonts and app icons into public/. They belong to Apple and the app
# makers, so they are made on your machine and never committed.
set -e
cd "$(dirname "$0")/.."
mkdir -p public/fonts public/icons

cp /System/Library/Fonts/SFNS.ttf public/fonts/sans.ttf
cp /System/Library/Fonts/SFNSMono.ttf public/fonts/mono.ttf

types=/System/Library/CoreServices/CoreTypes.bundle/Contents/Resources
icon() {
  sips -s format png -Z 256 "$2" --out "public/icons/$1.png" >/dev/null
}
icon finder /System/Library/CoreServices/Finder.app/Contents/Resources/Finder.icns
icon chrome "/Applications/Google Chrome.app/Contents/Resources/app.icns"
icon mail /System/Applications/Mail.app/Contents/Resources/ApplicationIcon.icns
icon messages /System/Applications/Messages.app/Contents/Resources/AppIcon.icns
icon notes /System/Applications/Notes.app/Contents/Resources/AppIcon.icns
icon terminal /System/Applications/Utilities/Terminal.app/Contents/Resources/Terminal.icns
icon vscode "/Applications/Visual Studio Code.app/Contents/Resources/Code.icns"
icon settings "/System/Applications/System Settings.app/Contents/Resources/Settings.icns"
icon downloads "$types/DownloadsFolder.icns"
icon trash "$types/TrashIcon.icns"
