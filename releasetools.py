#
# Copyright (C) 2026 The LineageOS Project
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
#
"""The Pie update-binary reads every property as empty on recoveries with the pre-O property
format (TWRP 3.0.2), so the stock device assert always fails there. Keep it, and also accept a
recovery whose own getprop or default.prop names the device."""

DEVICE = "coreprimevelte"
ASSERT = 'assert(getprop("ro.product.device")'


def FullOTA_Assertions(info):
  lines = info.script.script
  hits = [i for i, l in enumerate(lines) if l.startswith(ASSERT)]
  assert len(hits) == 1, "device assert not found in updater-script"
  sh = ("[ x$(getprop ro.product.device) = x%s ] || "
        "grep -q ^ro.product.device=%s$ /default.prop" % (DEVICE, DEVICE))
  lines[hits[0]] = (
      'assert(getprop("ro.product.device") == "%s" || getprop("ro.build.product") == "%s" ||\n'
      '    run_program("/sbin/sh", "-c", "%s") == "0" ||\n'
      '    abort("E3004: This package is for device: %s."););'
      % (DEVICE, DEVICE, sh, DEVICE))
