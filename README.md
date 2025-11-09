# Bluetooth Voice Call

A peer-to-peer voice calling application that works over Bluetooth without requiring an internet connection.

## Features

- Unique device ID generation (PAW-XXXX format)
- Bluetooth device discovery and pairing
- Voice calling between nearby devices
- In-call controls (mute, speaker, end call)
- Works completely offline

## Requirements

- Android 8.0 (API level 26) or higher
- Bluetooth 4.0 or higher
- Runtime permissions for Bluetooth, Location, and Microphone

## Setup

1. Clone this repository
2. Open the project in Android Studio
3. Build and run on your Android device

## Testing

1. Install the app on at least two Android devices
2. Ensure Bluetooth is enabled on both devices
3. Note the unique ID shown on each device
4. Use one device to call the other by entering its ID
5. Accept the call on the receiving device

## Permissions

The app requires the following permissions:
- BLUETOOTH: For Bluetooth communication
- BLUETOOTH_ADMIN: For device discovery and connection
- ACCESS_FINE_LOCATION: Required for Bluetooth scanning on Android 10+
- RECORD_AUDIO: For capturing voice during calls

## Limitations

- Range is limited by Bluetooth capabilities (typically 10-30m)
- Audio quality depends on Bluetooth version and codec support
- Only supports one active call at a time
