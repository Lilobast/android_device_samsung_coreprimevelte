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

# Inherit from pxa1908-common
-include device/samsung/pxa1908-common/BoardConfigCommon.mk

DEVICE_PATH := device/samsung/coreprimevelte

TARGET_OTA_ASSERT_DEVICE := coreprimevelte
TARGET_RELEASETOOLS_EXTENSIONS := $(DEVICE_PATH)

# Init
TARGET_PROVIDES_INIT_TARGET_RC := true
TARGET_LIBINIT_PXA1908_DEFINES_FILE := $(DEVICE_PATH)/init/init_coreprimevelte.cpp

# Properties
TARGET_SYSTEM_PROP += $(DEVICE_PATH)/system.prop

# Kernel
TARGET_KERNEL_SOURCE := kernel/samsung/coreprimevelte
TARGET_KERNEL_CONFIG := pxa1908_coreprimevelte_eur_defconfig
TARGET_KERNEL_ARCH := arm64
# Userspace is 32-bit ARM (like stock), so export 32-bit kernel headers.
# There is no arm defconfig for pxa1908; a generic one is enough for headers.
TARGET_KERNEL_HEADER_ARCH := arm
KERNEL_HEADER_DEFCONFIG := multi_v7_defconfig

# RIL (Pie): AOSP rild + AOSP libril (hardware/ril, HIDL radio service) loading the stock
# libsec-ril.so (BOARD_PROVIDES_LIBRIL := false in BoardConfigCommon.mk). The stock
# Lollipop rild/libril pair speaks the old socket protocol.
TARGET_USES_STOCK_RIL := false

# Shims for Lollipop blobs
# One line: make turns continuations into spaces, which the linker would keep in the paths.
TARGET_LD_SHIM_LIBS := /system/lib/hw/camera.stock.so|libui_shim.so:/system/lib/hw/camera.stock.so|libcamera_parameters_shim.so:/system/lib/libHWComposerGC.so|libui_shim.so:/system/lib/libGAL.so|libcutils_shim.so:/system/lib/libsec-ril.so|libcutils_shim.so:/system/lib/libsec-ril.so|libsecril_shim.so
TARGET_KERNEL_CROSS_COMPILE_PREFIX := aarch64-linux-android-
# Use the GCC 4.9 aarch64 toolchain bundled with LineageOS (stock kernel used 4.8)
KERNEL_TOOLCHAIN := $(abspath prebuilts/gcc/linux-x86/aarch64/aarch64-linux-android-4.9/bin)

#TARGET_GCC_VERSION_EXP := 4.9-linaro
#TARGET_TOOLS_PREFIX := prebuilts/gcc/linux-x86/arm/arm-linux-androideabi-$(TARGET_GCC_VERSION_EXP)/bin/arm-linux-androideabi-

BOARD_KERNEL_BASE         := 0x10000000
BOARD_KERNEL_CMDLINE      := 
BOARD_KERNEL_PAGESIZE     := 2048
BOARD_KERNEL_SEPARATED_DT := true
BOARD_KERNEL_IMAGE_NAME   := Image.gz
BOARD_DTBTOOL_ARGS        :=
BOARD_MKBOOTIMG_ARGS      := --unknown 0x3000000 --tags_offset 0x00000100 --seandroidenforce
BOARD_MKRECOVERYIMG_ARGS  := --unknown 0x3000000 --tags_offset 0x00000100 --seandroidenforce
BOARD_UBOOT_ARGS          := -A arm64 -O linux -T kernel -C gzip -a 01000000 -e 01000000 -n "pxa1928dkb linux"
BOARD_UBOOT_IMAGE_NAME    := uImage

# Partitions
BOARD_BOOTIMAGE_PARTITION_SIZE     := 16777216
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 16777216
BOARD_SYSTEMIMAGE_PARTITION_SIZE   := 1932525568
BOARD_USERDATAIMAGE_PARTITION_SIZE := 5518655488
BOARD_CACHEIMAGE_PARTITION_SIZE    := 209715200
BOARD_FLASH_BLOCK_SIZE             := 131072

# Filesystems
TARGET_USERIMAGES_USE_EXT4         := true
BOARD_CACHEIMAGE_FILE_SYSTEM_TYPE  := ext4

# Recovery
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery/root/etc/recovery.fstab

# TWRP Recovery (only when bootable/recovery-twrp is synced; otherwise LineageOS recovery)
ifneq ($(wildcard bootable/recovery-twrp/Android.mk),)
RECOVERY_VARIANT := twrp
endif
TW_THEME := portrait_hdpi
PRODUCT_COPY_FILES += $(DEVICE_PATH)/rootdir/etc/twrp.fstab:recovery/root/etc/twrp.fstab
TW_HAS_DOWNLOAD_MODE := true
TW_NO_REBOOT_BOOTLOADER := true
TW_EXCLUDE_SUPERSU := true

# Bring-up only: the 14.1 policy breaks Pie neverallow rules. Remove once sepolicy is ported.
SELINUX_IGNORE_NEVERALLOWS := true

# Pie bring-up: SELinux permissive is set in the kernel defconfig (CONFIG_CMDLINE);
# the bootloader ignores the boot.img cmdline.

# Vendor security patch level: the vendor blobs come from the stock G361FXXU1APB1 system
# (ro.build.version.security_patch=2016-02-01).
VENDOR_SECURITY_PATCH := 2016-02-01
