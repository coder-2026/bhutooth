package com.example.bluetoothvoicecall

import android.app.Application
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothManager
import android.content.Context
import com.example.bluetoothvoicecall.bluetooth.BluetoothController
import com.example.bluetoothvoicecall.bluetooth.BluetoothStateManager
import com.example.bluetoothvoicecall.audio.AudioManager
import com.example.bluetoothvoicecall.data.PreferencesManager
import timber.log.Timber

class BluetoothVoiceApplication : Application() {

    lateinit var bluetoothController: BluetoothController
    lateinit var audioManager: AudioManager
    lateinit var preferencesManager: PreferencesManager
    lateinit var bluetoothStateManager: BluetoothStateManager

    override fun onCreate() {
        super.onCreate()
        
        // Initialize logging
        if (BuildConfig.DEBUG) {
            Timber.plant(Timber.DebugTree())
        }
        
        // Initialize managers
        preferencesManager = PreferencesManager(this)
        
        // Initialize Bluetooth components
        val bluetoothManager = getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager
        val bluetoothAdapter = bluetoothManager.adapter ?: BluetoothAdapter.getDefaultAdapter()
        
        bluetoothStateManager = BluetoothStateManager(this, bluetoothAdapter)
        bluetoothController = BluetoothController(this, bluetoothAdapter, bluetoothStateManager)
        
        // Initialize audio manager
        audioManager = AudioManager(this)
        
        // Generate device ID if not exists
        if (preferencesManager.deviceId.isEmpty()) {
            preferencesManager.deviceId = generateDeviceId()
        }
        
        Timber.d("Application started with device ID: ${preferencesManager.deviceId}")
    }
    
    private fun generateDeviceId(): String {
        val random = (100000..999999).random()
        return "PAW-$random"
    }
    
    override fun onTerminate() {
        super.onTerminate()
        // Clean up resources
        bluetoothController.cleanup()
        audioManager.release()
    }
}
