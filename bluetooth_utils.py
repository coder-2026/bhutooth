import asyncio
import json
from datetime import datetime
from typing import Dict, Callable, Optional, List
import uuid
from bleak import BleakScanner, BleakClient, BleakGATTCharacteristic
from bleak.backends.device import BLEDevice
import time

class BluetoothManager:
    def __init__(self, on_device_found=None, on_connected=None):
        self.on_device_found = on_device_found
        self.on_connected = on_connected
        self.connected = False
        self.client = None
        self.server = None
        self.running = False
        self.device_id = f"PAW-{str(int(time.time()))[-6:]}"
        self.devices: Dict[str, BLEDevice] = {}
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        # BLE UUIDs
        self.SERVICE_UUID = "0000ffe0-0000-1000-8000-00805f9b34fb"
        self.CHARACTERISTIC_UUID = "0000ffe1-0000-1000-8000-00805f9b34fb"
        self.DEVICE_NAME = f"VoiceCall-{self.device_id}"
        
    def start_discovery(self):
        """Start discovering nearby BLE devices"""
        async def discover():
            try:
                scanner = BleakScanner(detection_callback=self._detection_callback)
                await scanner.start()
                while self.running:
                    await asyncio.sleep(2)
                    # Keep scanning
                await scanner.stop()
            except Exception as e:
                print(f"Discovery error: {e}")
        
        self.running = True
        asyncio.run_coroutine_threadsafe(discover(), self.loop)
        
    def _detection_callback(self, device: BLEDevice, advertisement_data):
        """Handle discovered BLE devices"""
        if device.address not in self.devices and device.name and 'VoiceCall-' in device.name:
            self.devices[device.address] = device
            if self.on_device_found:
                self.on_device_found({
                    'address': device.address,
                    'name': device.name,
                    'last_seen': datetime.now().isoformat()
                })
    
    def stop_discovery(self):
        """Stop device discovery"""
        self.running = False
        # Let the discovery coroutine finish
        time.sleep(1)
    
    async def _connect_async(self, address):
        """Async connect to a BLE device"""
        try:
            device = self.devices.get(address)
            if not device:
                print(f"Device {address} not found")
                return False
                
            self.client = BleakClient(device)
            await self.client.connect()
            
            # Enable notifications
            await self.client.start_notify(
                self.CHARACTERISTIC_UUID,
                self._notification_handler
            )
            
            self.connected = True
            if self.on_connected:
                self.on_connected(True)
            return True
            
        except Exception as e:
            print(f"Connection error: {e}")
            self.connected = False
            if self.on_connected:
                self.on_connected(False)
            return False
    
    def connect(self, address):
        """Connect to a BLE device (synchronous wrapper)"""
        return self.loop.run_until_complete(self._connect_async(address))
    
    async def _start_server_async(self, on_client_connected=None):
        """Start a BLE server (peripheral)"""
        from bleak import BleakServer
        
        def on_connect(device):
            print(f"Device {device} connected")
            self.connected = True
            if on_client_connected:
                on_client_connected(device.address)
        
        async def on_disconnect(device):
            print(f"Device {device} disconnected")
            self.connected = False
        
        self.server = BleakServer(
            self.SERVICE_UUID,
            name=self.DEVICE_NAME,
            connected_callback=on_connect,
            disconnected_callback=on_disconnect
        )
        
        # Add characteristic for data transfer
        await self.server.add_characteristic(
            self.CHARACTERISTIC_UUID,
            self._on_data_received,
            "read,write,notify"
        )
        
        await self.server.start()
        print(f"BLE server started: {self.server.address}")
        
        try:
            while self.running:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            pass
        finally:
            await self.server.stop()
    
    def start_server(self, on_client_connected=None):
        """Start BLE server (synchronous wrapper)"""
        asyncio.run_coroutine_threadsafe(
            self._start_server_async(on_client_connected),
            self.loop
        )
    
    def _on_data_received(self, data):
        """Handle incoming data"""
        print(f"Received data: {data}")
        # Handle incoming data here
    
    async def _send_data_async(self, data):
        """Send data through BLE"""
        if self.connected and self.client:
            try:
                await self.client.write_gatt_char(
                    self.CHARACTERISTIC_UUID,
                    data.encode() if isinstance(data, str) else data,
                    response=True
                )
                return True
            except Exception as e:
                print(f"Send error: {e}")
                self.connected = False
        return False
    
    def send_data(self, data):
        """Send data (synchronous wrapper)"""
        if not self.connected or not self.client:
            return False
            
        future = asyncio.run_coroutine_threadsafe(
            self._send_data_async(data),
            self.loop
        )
        return future.result()
    
    def _notification_handler(self, sender: BleakGATTCharacteristic, data: bytearray):
        """Handle incoming BLE notifications"""
        try:
            # Process incoming data here
            print(f"Received data: {data.decode()}")
        except Exception as e:
            print(f"Notification error: {e}")
    
    async def _disconnect_async(self):
        """Close BLE connections"""
        try:
            if self.client and self.client.is_connected:
                await self.client.stop_notify(self.CHARACTERISTIC_UUID)
                await self.client.disconnect()
            if self.server:
                await self.server.stop()
        except Exception as e:
            print(f"Disconnect error: {e}")
        finally:
            self.connected = False
    
    def disconnect(self):
        """Close connections (synchronous wrapper)"""
        if self.loop.is_running():
            future = asyncio.run_coroutine_threadsafe(
                self._disconnect_async(),
                self.loop
            )
            future.result()
