package com.example.bluetoothvoicecall.ui

import android.Manifest
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothDevice
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioManager
import android.os.Build
import android.os.Bundle
import android.util.Log
import android.view.View
import android.widget.AdapterView
import android.widget.ArrayAdapter
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import com.example.bluetoothvoicecall.R
import com.example.bluetoothvoicecall.audio.AudioRecorder
import com.example.bluetoothvoicecall.bluetooth.BluetoothController
import com.example.bluetoothvoicecall.bluetooth.BluetoothDeviceAdapter
import com.example.bluetoothvoicecall.bluetooth.BluetoothService
import com.example.bluetoothvoicecall.databinding.ActivityMainBinding
import com.karumi.dexter.Dexter
import com.karumi.dexter.MultiplePermissionsReport
import com.karumi.dexter.PermissionToken
import com.karumi.dexter.listener.PermissionRequest
import com.karumi.dexter.listener.multi.MultiplePermissionsListener

class MainActivity : AppCompatActivity() {
    private lateinit var binding: ActivityMainBinding
    private lateinit var bluetoothController: BluetoothController
    private lateinit var audioRecorder: AudioRecorder
    private lateinit var bluetoothAdapter: BluetoothDeviceAdapter
    private var isRecording = false
    private var isConnected = false

    private val requestPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        if (isGranted) {
            initializeBluetooth()
        } else {
            Toast.makeText(this, "Permission required to use Bluetooth", Toast.LENGTH_SHORT).show()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        // Initialize audio manager
        volumeControlStream = AudioManager.STREAM_VOICE_CALL

        // Initialize Bluetooth controller
        bluetoothController = BluetoothController(this, bluetoothCallback)
        audioRecorder = AudioRecorder()

        setupUI()
        checkAndRequestPermissions()
    }

    private fun setupUI() {
        // Setup device list
        bluetoothAdapter = BluetoothDeviceAdapter(this, R.layout.item_bluetooth_device, ArrayList())
        binding.deviceList.adapter = bluetoothAdapter

        // Setup click listeners
        binding.scanButton.setOnClickListener {
            if (bluetoothController.isBluetoothEnabled) {
                scanDevices()
            } else {
                requestEnableBluetooth()
            }
        }

        binding.recordButton.setOnClickListener {
            if (isConnected) {
                toggleRecording()
            } else {
                Toast.makeText(this, "Connect to a device first", Toast.LENGTH_SHORT).show()
            }
        }

        // Handle device selection
        binding.deviceList.onItemClickListener = AdapterView.OnItemClickListener { _, _, position, _ ->
            val device = bluetoothAdapter.getItem(position)
            device?.let { connectToDevice(it) }
        }
    }

    private fun checkAndRequestPermissions() {
        val permissions = mutableListOf(
            Manifest.permission.BLUETOOTH,
            Manifest.permission.BLUETOOTH_ADMIN,
            Manifest.permission.ACCESS_FINE_LOCATION,
            Manifest.permission.RECORD_AUDIO
        )

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            permissions.add(Manifest.permission.BLUETOOTH_CONNECT)
            permissions.add(Manifest.permission.BLUETOOTH_SCAN)
        }

        Dexter.withContext(this)
            .withPermissions(permissions)
            .withListener(object : MultiplePermissionsListener {
                override fun onPermissionsChecked(report: MultiplePermissionsReport) {
                    if (report.areAllPermissionsGranted()) {
                        initializeBluetooth()
                    } else {
                        Toast.makeText(
                            this@MainActivity,
                            "All permissions are required to use this app",
                            Toast.LENGTH_SHORT
                        ).show()
                    }
                }

                override fun onPermissionRationaleShouldBeShown(
                    permissions: MutableList<PermissionRequest>?,
                    token: PermissionToken?
                ) {
                    token?.continuePermissionRequest()
                }
            }).check()
    }

    private fun initializeBluetooth() {
        if (!bluetoothController.isBluetoothSupported) {
            Toast.makeText(this, "Bluetooth is not supported on this device", Toast.LENGTH_SHORT).show()
            finish()
            return
        }

        if (!bluetoothController.isBluetoothEnabled) {
            requestEnableBluetooth()
        } else {
            setupBluetooth()
        }
    }

    private fun requestEnableBluetooth() {
        val enableBtIntent = Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE)
        if (ActivityCompat.checkSelfPermission(
                this,
                Manifest.permission.BLUETOOTH_CONNECT
            ) == PackageManager.PERMISSION_GRANTED
        ) {
            startActivityForResult(enableBtIntent, REQUEST_ENABLE_BT)
        }
    }

    private fun setupBluetooth() {
        // Set up Bluetooth controller
        bluetoothController.setup()
        
        // Make device discoverable
        val discoverableIntent = Intent(BluetoothAdapter.ACTION_REQUEST_DISCOVERABLE).apply {
            putExtra(BluetoothAdapter.EXTRA_DISCOVERABLE_DURATION, 300) // 5 minutes
        }
        startActivity(discoverableIntent)
    }

    private fun scanDevices() {
        if (bluetoothController.isDiscovering) {
            bluetoothController.cancelDiscovery()
            binding.scanButton.text = getString(R.string.scan)
        } else {
            bluetoothAdapter.clear()
            binding.scanButton.text = getString(R.string.scanning)
            bluetoothController.startDiscovery()
            
            // Stop scanning after 10 seconds
            binding.scanButton.postDelayed({
                if (bluetoothController.isDiscovering) {
                    bluetoothController.cancelDiscovery()
                    binding.scanButton.text = getString(R.string.scan)
                }
            }, 10000)
        }
    }

    private fun connectToDevice(device: BluetoothDevice) {
        if (isConnected) {
            bluetoothController.disconnect()
        }
        
        binding.statusText.text = getString(R.string.connecting, device.name ?: device.address)
        bluetoothController.connect(device)
    }

    private fun toggleRecording() {
        if (isRecording) {
            // Stop recording
            audioRecorder.stopRecording()
            binding.recordButton.text = getString(R.string.start_recording)
            isRecording = false
        } else {
            // Start recording
            if (audioRecorder.startRecording()) {
                binding.recordButton.text = getString(R.string.stop_recording)
                isRecording = true
            } else {
                Toast.makeText(this, "Failed to start recording", Toast.LENGTH_SHORT).show()
            }
        }
    }

    // Bluetooth callback
    private val bluetoothCallback = object : BluetoothController.BluetoothCallback {
        override fun onDeviceDiscovered(device: BluetoothDevice) {
            runOnUiThread {
                bluetoothAdapter.add(device)
                bluetoothAdapter.notifyDataSetChanged()
            }
        }

        override fun onDeviceConnected(device: BluetoothDevice) {
            runOnUiThread {
                isConnected = true
                binding.statusText.text = getString(R.string.connected_to, device.name ?: device.address)
                binding.recordButton.isEnabled = true
            }
        }

        override fun onDeviceDisconnected() {
            runOnUiThread {
                isConnected = false
                isRecording = false
                binding.statusText.text = getString(R.string.disconnected)
                binding.recordButton.isEnabled = false
                binding.recordButton.text = getString(R.string.start_recording)
            }
        }

        override fun onError(message: String) {
            runOnUiThread {
                Toast.makeText(this@MainActivity, message, Toast.LENGTH_SHORT).show()
            }
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        bluetoothController.onDestroy()
        if (isRecording) {
            audioRecorder.stopRecording()
        }
    }

    companion object {
        private const val REQUEST_ENABLE_BT = 1
    }
}
