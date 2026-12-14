# Widevine L3 add-on (bring your own firmware)

This LineageOS 16.0 build for the SM-G361F does not include Widevine.
Google's Widevine CDM is closed source, and its licence does not allow passing it on.
Without Widevine, apps that need DRM (Netflix, Prime Video, Disney+, Spotify downloads, …) refuse to play.

The ROM is ready for it, though. It declares the Widevine HAL, labels it for SELinux and contains the open-source libraries it needs.
You only have to supply the two closed files yourself, taken from official Samsung firmware for another phone.
`make_widevine_addon.py` turns them into a TWRP-flashable zip for your own phone.

**The resulting zip contains Google/Samsung files. Use it on your own phone; don't share or upload it.**

## What you need

- Official Samsung firmware for the **Galaxy J3 2017, SM-J330FN, Android 9**. Tested: `J330FNXXS4CUD5`; other Android 9 J330FN versions should work.
  Download it from Samsung's servers with a firmware tool you trust (for example Frija or Bifrost), or from a firmware site you trust.
  You need the full firmware zip, or only the `AP_….tar.md5` inside it.
- Python 3.6 or newer.
- lz4: either the `lz4` command (`apt install lz4`, `brew install lz4`, or `lz4.exe` from github.com/lz4/lz4 in your PATH), or `pip install lz4`.
- About 4 GB of free temporary disk space.
- TWRP for the SM-G361F. Use 3.7.0_9 built on 2026-12-14 or later, so that the add-on survives ROM updates (see below).

## Making the add-on

```
python3 make_widevine_addon.py SM-J330FN_..._J330FNXXS4CUD5_fac.zip -o out
```

The input can also be the `AP_*.tar.md5` file, an extracted `system.img`/`vendor.img` (.lz4, sparse or raw), or a folder containing `vendor/lib/libwvhidl.so` and `vendor/bin/hw/android.hardware.drm@1.1-service.widevine`.

The script checks the files against the md5 of the tested version and warns if they differ.
It writes two zips:

- `widevine-l3-addon-coreprimevelte.zip` installs Widevine.
- `widevine-l3-addon-remove-coreprimevelte.zip` removes it again.

## Installing

1. In TWRP, flash the ROM (if you haven't yet), then flash `widevine-l3-addon-coreprimevelte.zip`.
   Install from storage or `adb sideload` both work.
2. Reboot.

The add-on installs a script in `/system/addon.d`, so ROM updates flashed in TWRP keep it.
TWRP builds before 2026-12-14 could not unmount `/system` during ROM installs, and lost files restored by addon.d.
With those builds, flash the add-on again after every ROM update.

## Checking it works

`wvcheck/` holds a small test program that asks Android's MediaDrm about Widevine, with no app to install:

```
adb push wvcheck/wvcheck.jar /data/local/tmp/
adb shell CLASSPATH=/data/local/tmp/wvcheck.jar app_process /system/bin WvCheck
```

Expected output: `Widevine supported: true`, `securityLevel: L3`, `systemId: 4445`.
"not provisioned yet" is normal: the device certificate is fetched from Google the first time a streaming app uses Widevine.

## Limits

- **L3 only.** This is software DRM, so streaming services limit video to SD (about 480p–540p).
  L1 (HD) would need a keybox provisioned into this phone's secure hardware by Samsung, which it never got.
- Google can revoke an L3 CDM version. If streaming apps stop working after some time, a newer Android 9 J330FN firmware may help.
