# Copyright (C) 2015 The CyanogenMod Project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# Overlay
DEVICE_PACKAGE_OVERLAYS += $(LOCAL_PATH)/overlay

# Proprietary files
$(call inherit-product, vendor/samsung/coreprimevelte/coreprimevelte-vendor.mk)

# Audio Configs
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/audio/audio_swvol_element.xml:system/etc/audio_swvol_element.xml \
    $(LOCAL_PATH)/configs/audio/audio_basic_element_codec.xml:system/etc/audio_basic_element_codec.xml \
    $(LOCAL_PATH)/configs/audio/audio_basic_element_apu.xml:system/etc/audio_basic_element_apu.xml \
    $(LOCAL_PATH)/configs/audio/platform_audio_config.xml:system/etc/platform_audio_config.xml \
    $(LOCAL_PATH)/configs/audio/audio_virtualpath_config.xml:system/etc/audio_virtualpath_config.xml \
    $(LOCAL_PATH)/configs/audio/audio_path_config_apu.xml:system/etc/audio_path_config_apu.xml \
    $(LOCAL_PATH)/configs/audio/audio_path_config_codec.xml:system/etc/audio_path_config_codec.xml \
    $(LOCAL_PATH)/configs/audio/audio_gain_config.xml:system/etc/audio_gain_config.xml \
    $(LOCAL_PATH)/configs/audio/audio_gain_calibration.xml:system/etc/audio_gain_calibration.xml \
    $(LOCAL_PATH)/configs/audio/audio_swvol_calibration_def.xml:system/etc/audio_swvol_calibration_def.xml \
    $(LOCAL_PATH)/configs/audio/audio_swvol_config.xml:system/etc/audio_swvol_config.xml \
    $(LOCAL_PATH)/configs/audio/audio_effect_config.xml:system/etc/audio_effect_config.xml \
    $(LOCAL_PATH)/configs/audio/audio_voice_calibration_ap.nvm:system/etc/audio_voice_calibration_ap.nvm \
    $(LOCAL_PATH)/configs/audio/audio_policy.conf:system/etc/audio_policy.conf

# Media
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/media/media_profiles.xml:system/etc/media_profiles.xml
	
# NFC
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/nfc/libnfc-brcm.conf:system/etc/libnfc-brcm.conf \
    $(LOCAL_PATH)/configs/nfc/libnfc-brcm-20795a20.conf:system/etc/libnfc-brcm-20795a20.conf \
    $(LOCAL_PATH)/configs/nfc/libnfc-brcm-20795a20.conf:system/etc/libnfc-nci-20795a20.conf \
    $(LOCAL_PATH)/configs/nfc/libnfc-nci.conf:system/etc/libnfc-nci.conf

# Ramdisk
PRODUCT_PACKAGES += \
    init.tel.rc \
    init.wifi.rc \
    fstab.pxa1908 \
    fstab_lpm.pxa1908

# Wifi
PRODUCT_PACKAGES += \
    p2p_supplicant_overlay.conf \
    wpa_supplicant_overlay.conf \
    wpa_supplicant.conf

# I want busybox :)
PRODUCT_PACKAGES += busybox

# Inherit from 
$(call inherit-product, device/samsung/pxa1908-common/pxa1908-common.mk)

# USB: file transfer (MTP) only. USB debugging is off on a clean install: turn it on in
# Developer options (ro.adb.secure=1, so the build does not append adb by itself).
PRODUCT_DEFAULT_PROPERTY_OVERRIDES += \
    persist.sys.usb.config=mtp

# Root access: off on a clean install ("adb root" is refused). Developer options >
# Root access > ADB only turns adb root on.
PRODUCT_DEFAULT_PROPERTY_OVERRIDES += \
    persist.sys.root_access=0


# HWUI: the Skia GL pipeline (with the external/skia fixes for the Vivante GC7000UL) renders the
# heavy SystemUI scenes (quick settings) at 60 fps where the HWUI GL pipeline drops frames.
# debug.hwui.renderer=opengl switches apps back to the HWUI GL pipeline (read at app start).
PRODUCT_PROPERTY_OVERRIDES += \
    debug.hwui.renderer=skiagl

# Widevine L3 from a local-only folder, if present (blobs are not redistributable)
$(call inherit-product-if-exists, vendor/samsung/widevine/widevine.mk)
