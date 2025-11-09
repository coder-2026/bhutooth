[app]

# (str) Title of your application
title = Bluetooth Voice Call

# (str) Package name
package.name = bluetoothvoicecall

# (str) Package domain (needed for android/ios packaging)
package.domain = org.example

# (str) Version of the application
version = 0.1

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas,ttf,json

# (list) Application requirements
requirements = python3,kivy==2.1.0,pyjnius,android,plyer,asyncio

# (str) Custom source folders for requirements
# Sets the entrypoint for android
android.entrypoint = org.kivy.android.PythonActivity

# (str) The format used to create the APK
# Valid values are: 'debug', 'release'
android.build_tool_available = True

# (list) Android permissions
android.permissions = BLUETOOTH, BLUETOOTH_ADMIN, BLUETOOTH_CONNECT, BLUETOOTH_SCAN, RECORD_AUDIO, INTERNET, ACCESS_FINE_LOCATION, ACCESS_COARSE_LOCATION, MODIFY_AUDIO_SETTINGS

# (int) Android API to use
android.api = 31

# (int) Minimum API required
android.minapi = 21

# (int) Android SDK version to use
android.sdk = 30

# (str) Android NDK version to use
android.ndk = 23b

# (bool) Enable AndroidX support
android.enable_androidx = True

# (str) The Android arch to build for, choices: armeabi-v7a, arm64-v8a, x86, x86_64
android.arch = armeabi-v7a

# (str) The Android SDK directory (if empty, it will be automatically downloaded.)
android.sdk_path = %LOCALAPPDATA%\Android\Sdk

# (str) The Android NDK directory (if empty, it will be automatically downloaded.)
android.ndk_path = %LOCALAPPDATA%\Android\Sdk\ndk\25.1.8937393

# (bool) If True, then automatically accept SDK license agreements.
android.accept_sdk_license = True
