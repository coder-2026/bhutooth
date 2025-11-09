package com.example.bluetoothvoicecall.bluetooth

import android.bluetooth.*
import android.content.Context
import android.media.AudioManager
import android.util.Log
import com.example.bluetoothvoicecall.audio.AudioManager
import com.example.bluetoothvoicecall.data.model.BluetoothDeviceModel
import com.example.bluetoothvoicecall.utils.Constants
import java.io.IOException
import java.util.*

class BluetoothController(
    private val context: Context,
    private val bluetoothAdapter: BluetoothAdapter,
    private val bluetoothStateManager: BluetoothStateManager
) {
    private var bluetoothSocket: BluetoothSocket? = null
    private var connectedDevice: BluetoothDevice? = null
    private var audioManager: AudioManager? = null

    private val bluetoothReceiver = object : android.content.BroadcastReceiver() {
        override fun onReceive(context: Context, intent: android.content.Intent) {
            when (intent.action) {
                BluetoothDevice.ACTION_FOUND -> {
                    val device: BluetoothDevice? = 
                        intent.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE)
                    device?.let { 
                        onDeviceDiscovered(BluetoothDeviceModel(
                            name = it.name ?: "Unknown Device",
                            address = it.address,
                            isBonded = it.bondState == BluetoothDevice.BOND_BONDED
                        ))
                    }
                }
                BluetoothAdapter.ACTION_DISCOVERY_FINISHED -> {
                    onDiscoveryFinished()
                }
            }
        }
    }

    // Callbacks
    var onDeviceDiscovered: (BluetoothDeviceModel) -> Unit = {}
    var onDiscoveryFinished: () -> Unit = {}
    var onConnectionStateChanged: (isConnected: Boolean) -> Unit = {}
    var onAudioStreamConnected: () -> Unit = {}
    var onAudioStreamDisconnected: () -> Unit = {}
    var onError: (String) -> Unit = {}

    init {
        // Register for broadcasts when a device is discovered
        val filter = android.content.IntentFilter().apply {
            addAction(BluetoothDevice.ACTION_FOUND)
            addAction(BluetoothAdapter.ACTION_DISCOVERY_FINISHED)
        }
        context.registerReceiver(bluetoothReceiver, filter)
    }

    fun startDiscovery() {
        if (!bluetoothAdapter.isEnabled) {
            onError("Bluetooth is disabled")
            return
        }
        
        if (bluetoothAdapter.isDiscovering) {
            bluetoothAdapter.cancelDiscovery()
        }
        
        bluetoothAdapter.startDiscovery()
    }

    fun stopDiscovery() {
        if (bluetoothAdapter.isDiscovering) {
            bluetoothAdapter.cancelDiscovery()
        }
    }

    fun connectToDevice(device: BluetoothDevice) {
        try {
            // Cancel discovery because it's resource-intensive
            stopDiscovery()
            
            // Get a BluetoothSocket to connect with the given BluetoothDevice
            bluetoothSocket = device.createRfcommSocketToServiceRecord(Constants.BLUETOOTH_UUID)
            bluetoothSocket?.let { socket ->
                // Connect to the device through the socket
                socket.connect()
                connectedDevice = device
                onConnectionStateChanged(true)
                setupAudioStream()
            }
        } catch (e: IOException) {
            onError("Failed to connect: ${e.message}")
            cleanup()
        }
    }

    private fun setupAudioStream() {
        try {
            audioManager = AudioManager(context)
            audioManager?.mode = AudioManager.MODE_IN_CALL
            audioManager?.isSpeakerphoneOn = false
            audioManager?.isBluetoothScoOn = true
            audioManager?.startBluetoothSco()
            
            // Notify that audio stream is ready
            onAudioStreamConnected()
        } catch (e: Exception) {
            onError("Failed to setup audio: ${e.message}")
        }
    }

    fun startVoiceCall() {
        // Implementation for starting voice call
        // This would involve setting up audio recording and streaming
        audioManager?.isMicrophoneMute = false
    }

    fun endCall() {
        try {
            audioManager?.stopBluetoothSco()
            audioManager?.mode = AudioManager.MODE_NORMAL
            
            bluetoothSocket?.close()
            bluetoothSocket = null
            connectedDevice = null
            
            onAudioStreamDisconnected()
            onConnectionStateChanged(false)
        } catch (e: IOException) {
            Log.e(TAG, "Error closing socket: ${e.message}")
        }
    }

    fun cleanup() {
        try {
            context.unregisterReceiver(bluetoothReceiver)
            endCall()
            audioManager = null
        } catch (e: Exception) {
            Log.e(TAG, "Error during cleanup: ${e.message}")
        }
    }

    companion object {
        private const val TAG = "BluetoothController"
    }
}
