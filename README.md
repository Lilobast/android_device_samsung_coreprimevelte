Device Tree For Samsung Galaxy Core Prime VE LTE
=================================================

Basic   | Spec Sheet
-------:|:-------------------------
CPU     | Quad-core 1.2 GHz Cortex-A53
CHIPSET | PXA1908
GPU     | Vivante GC7000UL
Memory  | 1GB RAM
Shipped Android Version | 5.1
Storage | 8GB
MicroSD | Up to 64GB
Battery | 2600 mAh
Display | 4.5"

LineageOS 16.0 (Android 9) for the SM-G361F (`coreprimevelte`), ported from the `lineage-14.1`
branch. The 3.14 kernel carries backports for Pie: android-3.18 binder, ambient capabilities,
FunctionFS for adb, getrandom(2) and mmap_rnd_bits.

## Build environment
Ubuntu 18.04, OpenJDK 8, Python 2.7 and 3.6, git-lfs, about 110 GB of free space.
```
export LC_ALL=C
```

## Building
Local manifest, `.repo/local_manifests/coreprimevelte.xml`:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<manifest>
  <remote name="port" fetch="https://github.com/Lilobast" revision="lineage-16.0" />
  <remote name="pxa" fetch="https://github.com/pxa1908-devices" revision="lineage-14.1" />

  <project path="device/samsung/coreprimevelte" name="android_device_samsung_coreprimevelte" remote="port" />
  <project path="device/samsung/pxa1908-common" name="android_device_samsung_pxa1908-common" remote="port" />
  <project path="device/samsung/mrvl-common" name="android_device_samsung_mrvl-common" remote="port" />
  <project path="device/marvell/sepolicy" name="android_device_marvell_sepolicy" remote="pxa" />
  <project path="kernel/samsung/coreprimevelte" name="android_kernel_samsung_coreprimevelte" remote="port" clone-depth="1" />
  <project path="vendor/samsung/coreprimevelte" name="android_vendor_samsung_coreprimevelte" remote="port" clone-depth="1" />

  <project path="hardware/marvell/audio" name="android_hardware_marvell_audio" remote="port" />
  <project path="hardware/marvell/bootimage" name="android_hardware_marvell_bootimage" remote="port" />
  <project path="hardware/marvell/display" name="android_hardware_marvell_display" remote="port" />
  <project path="hardware/marvell/fm" name="android_hardware_marvell_fm" remote="port" />
  <project path="hardware/marvell/gps" name="android_hardware_marvell_gps" remote="port" />
  <project path="hardware/marvell/keymaster" name="android_hardware_marvell_keymaster" remote="port" />
  <project path="hardware/marvell/libMarvellWireless" name="android_hardware_marvell_libMarvellWireless" remote="port" />
  <project path="hardware/marvell/MarvellWirelessDaemon" name="android_hardware_marvell_MarvellWirelessDaemon" remote="port" />
  <project path="hardware/marvell/libmvmem" name="android_hardware_marvell_libmvmem" remote="port" />
  <project path="hardware/marvell/libprebuilt" name="android_hardware_marvell_libprebuilt" remote="port" />
  <project path="hardware/marvell/media" name="android_hardware_marvell_media" remote="port" />
  <project path="hardware/marvell/pxa1908" name="android_hardware_marvell_pxa1908" remote="pxa" />
  <project path="hardware/marvell/vendor-libs" name="android_hardware_marvell_vendor-libs" remote="port" />
  <project path="hardware/marvell/wlan" name="android_hardware_marvell_wlan" remote="port" />

  <project path="hardware/samsung" name="LineageOS/android_hardware_samsung" remote="github" revision="lineage-16.0" clone-depth="1" />
</manifest>
```
Then:
```
repo init -u https://github.com/LineageOS/android.git -b lineage-16.0
repo sync -c -j8
(cd external/chromium-webview/prebuilt/arm && git lfs install --local && git lfs pull)
device/samsung/coreprimevelte/coreprimevelte_patchs/apply.sh
source build/envsetup.sh && lunch lineage_coreprimevelte-userdebug && mka bacon
```
`coreprimevelte_patchs/<project>/*.patch` are 51 commits on 17 LineageOS projects (art, bionic, build/make,
external/skia, frameworks/av, base, native, hardware/interfaces, hardware/marvell/bt, hardware/ril, FMRadio,
Settings, Trebuchet, system/core, system/nfc, vendor/lineage, lineage-sdk). `apply.sh` applies them with `git am` and
checks the result against the trees of the release (`release-trees.txt`); re-running is safe.

The update-binary of a Pie zip cannot read TWRP 3.0.2's property format. `releasetools.py` therefore
makes the device check of the zip also accept the recovery's own getprop or default.prop, so the same
zip installs from TWRP 3.0.2 and newer and still refuses other devices.

## Status (2026-12-01 build)
Works: GPU UI with HWC composition, 720p/1080p hardware video, screen recording, camera preview,
photos and video recording (back camera), audio, Wi-Fi, Bluetooth, NFC, sensors, GPS engine, MTP,
modem (baseband, IMEI, SIM state), offline charging, zram swap, LiveDisplay, secure adb, SELinux
enforcing (the Marvell modem/GPS/wireless daemons are permissive domains).

Security: the LineageOS 16.0 sources carry the Android backports up to the November 2025 bulletin
(shown as 2025-11-01). The kernel is Linux 3.14.79 (the last 3.14 release) with about 350 later fixes
from 3.16.y and 4.4.y, among them CVE-2016-5195, CVE-2017-7533, CVE-2019-11477/11478/11479,
CVE-2020-29661, CVE-2021-0920, CVE-2021-22555 and CVE-2021-33909, and is built with the Cortex-A53 erratum
workarounds (843419, 835769). It is not a maintained kernel: not everything
found since 2016 is fixed, and the vendor firmware and blobs stay at the level of the stock ROM.

Calls, SMS and mobile data follow the stock RIL formats but have never been tested with a SIM. Do
not rely on this build for emergency calls. Also not tested: front camera video, GPS outdoors, FM
with a headset, NFC tags, deep-sleep drain. Widevine is not included (the stock L3 blobs don't load
on Pie). HWUI uses the Skia GL pipeline (Skia fixed for the Vivante GPU); `debug.hwui.renderer=opengl`
switches apps back to the older HWUI GL pipeline.

## Credits
notnoelchannel and Nemirtingas for the original pxa1908 / coreprimevelte trees
([pxa1908-devices](https://github.com/pxa1908-devices)), and the LineageOS project.
