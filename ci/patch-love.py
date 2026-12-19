#!/usr/bin/env python3
"""Patch the official LÖVE 11.5 iOS Xcode project for the KRFL build.

Usage: patch-love.py <love-src-dir> <bundle-id> <app-name> <marketing-version>

- love-ios.plist: landscape-only orientation, fullscreen, status bar hidden
- love.xcodeproj: bundle id, product name handled via xcodebuild overrides,
  libz.dylib -> libz.tbd (modern SDKs no longer ship libz.dylib)
"""
import re
import sys
import pathlib

src = pathlib.Path(sys.argv[1])
bundle_id = sys.argv[2]
app_name = sys.argv[3]
marketing_version = sys.argv[4]

xcode_dir = src / "platform" / "xcode"

# ---- 1. patch love-ios.plist ------------------------------------------------
plist_path = xcode_dir / "ios" / "love-ios.plist"
plist = plist_path.read_text()

# landscape only (Kingdom Rush is a landscape game)
plist = plist.replace(
    """<key>UISupportedInterfaceOrientations</key>
	<array>
		<string>UIInterfaceOrientationPortrait</string>
		<string>UIInterfaceOrientationLandscapeLeft</string>
		<string>UIInterfaceOrientationLandscapeRight</string>
	</array>""",
    """<key>UISupportedInterfaceOrientations</key>
	<array>
		<string>UIInterfaceOrientationLandscapeLeft</string>
		<string>UIInterfaceOrientationLandscapeRight</string>
	</array>""",
)
plist = plist.replace(
    """<key>UISupportedInterfaceOrientations~ipad</key>
	<array>
		<string>UIInterfaceOrientationPortrait</string>
		<string>UIInterfaceOrientationPortraitUpsideDown</string>
		<string>UIInterfaceOrientationLandscapeLeft</string>
		<string>UIInterfaceOrientationLandscapeRight</string>
	</array>""",
    """<key>UISupportedInterfaceOrientations~ipad</key>
	<array>
		<string>UIInterfaceOrientationLandscapeLeft</string>
		<string>UIInterfaceOrientationLandscapeRight</string>
	</array>""",
)
# fullscreen game: hide status bar, require fullscreen
plist = plist.replace(
    "<key>LSRequiresIPhoneOS</key>",
    "<key>UIRequiresFullScreen</key>\n\t<true/>\n\t<key>UIStatusBarHidden</key>\n\t<true/>\n\t<key>UIStatusBarStyle</key>\n\t<string>UIStatusBarStyleBlackTranslucent</string>\n\t<key>LSRequiresIPhoneOS</key>",
)
# remove old UIStatusBarStyle entry (we re-added it above)
plist = plist.replace(
    "<key>UIStatusBarStyle</key>\n\t<string>UIStatusBarStyleLightContent</string>\n",
    "",
)
plist_path.write_text(plist)
print("patched", plist_path)

# ---- 2. patch love.xcodeproj/project.pbxproj -------------------------------
pbx_path = xcode_dir / "love.xcodeproj" / "project.pbxproj"
pbx = pbx_path.read_text()

# bundle id for both Debug/Release of love-ios target
pbx = pbx.replace(
    "PRODUCT_BUNDLE_IDENTIFIER = org.love2d.love;",
    f"PRODUCT_BUNDLE_IDENTIFIER = {bundle_id};",
)
# modern SDKs ship libz.tbd, not libz.dylib
pbx = pbx.replace("libz.dylib", "libz.tbd")
pbx_path.write_text(pbx)
print("patched", pbx_path)

# ---- 3. patch liblove.xcodeproj (deployment target sanity) ------------------
libpbx_path = xcode_dir / "liblove.xcodeproj" / "project.pbxproj"
libpbx = libpbx_path.read_text()
if "IPHONEOS_DEPLOYMENT_TARGET" not in libpbx:
    # insert into every iphoneos build configuration block
    libpbx = libpbx.replace(
        "SDKROOT = iphoneos;",
        "SDKROOT = iphoneos;\n\t\t\t\tIPHONEOS_DEPLOYMENT_TARGET = 13.0;",
    )
libpbx_path.write_text(libpbx)
print("patched", libpbx_path)

print(f"OK bundle={bundle_id} name={app_name} ver={marketing_version}")
