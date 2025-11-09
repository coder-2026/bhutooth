from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock, mainthread
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.graphics import Color, Rectangle
from kivy.utils import platform

import json
import time
import threading
import uuid

# Import Android-specific modules
try:
    from jnius import autoclass
    from android.permissions import request_permissions, Permission, check_permission
    from android.storage import app_storage_path
    from android import mActivity
    
    # Request necessary permissions
    if platform == 'android':
        request_permissions([
            Permission.BLUETOOTH,
            Permission.BLUETOOTH_ADMIN,
            Permission.BLUETOOTH_CONNECT,
            Permission.BLUETOOTH_SCAN,
            Permission.RECORD_AUDIO,
            Permission.INTERNET,
            Permission.ACCESS_FINE_LOCATION,
            Permission.ACCESS_COARSE_LOCATION
        ])
    
    # Import Android Bluetooth classes
    BluetoothAdapter = autoclass('android.bluetooth.BluetoothAdapter')
    BluetoothDevice = autoclass('android.bluetooth.BluetoothDevice')
    BluetoothSocket = autoclass('android.bluetooth.BluetoothSocket')
    UUID = autoclass('java.util.UUID')
    InputStream = autoclass('java.io.InputStream')
    OutputStream = autoclass('java.io.OutputStream')
    AudioRecord = autoclass('android.media.AudioRecord')
    AudioFormat = autoclass('android.media.AudioFormat')
    AudioManager = autoclass('android.media.AudioManager')
    AudioTrack = autoclass('android.media.AudioTrack')
    
    # Get the default Bluetooth adapter
    bluetooth_adapter = BluetoothAdapter.getDefaultAdapter()
    
    # UUID for SPP (Serial Port Profile)
    SPP_UUID = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB")
    
    # Audio settings
    SAMPLE_RATE = 44100
    CHANNEL_CONFIG = AudioFormat.CHANNEL_IN_MONO
    AUDIO_FORMAT = AudioFormat.ENCODING_PCM_16BIT
    BUFFER_SIZE = AudioRecord.getMinBufferSize(
        SAMPLE_RATE, CHANNEL_CONFIG, AUDIO_FORMAT
    ) * 2
    
    ANDROID = True
except:
    print("Not running on Android")
    ANDROID = False

class BluetoothConnection:
    def __init__(self):
        self.socket = None
        self.input_stream = None
        self.output_stream = None
        self.connected = False
        self.thread = None
        self.running = False
        self.callback = None
        
    def connect(self, device_address):
        if not ANDROID:
            print("Bluetooth not available on this platform")
            return False
            
        try:
            device = bluetooth_adapter.getRemoteDevice(device_address)
            self.socket = device.createInsecureRfcommSocketToServiceRecord(SPP_UUID)
            self.socket.connect()
            
            self.input_stream = self.socket.getInputStream()
            self.output_stream = self.socket.getOutputStream()
            self.connected = True
            
            # Start listening for incoming data
            self.running = True
            self.thread = threading.Thread(target=self._listen)
            self.thread.daemon = True
            self.thread.start()
            
            return True
            
        except Exception as e:
            print(f"Connection error: {e}")
            self.disconnect()
            return False
            
    def disconnect(self):
        self.running = False
        self.connected = False
        
        try:
            if self.input_stream:
                self.input_stream.close()
            if self.output_stream:
                self.output_stream.close()
            if self.socket:
                self.socket.close()
        except:
            pass
            
        self.input_stream = None
        self.output_stream = None
        self.socket = None
        
    def send(self, data):
        if not self.connected or not self.output_stream:
            return False
            
        try:
            self.output_stream.write(data)
            self.output_stream.flush()
            return True
        except:
            self.disconnect()
            return False
            
    def _listen(self):
        buffer = bytearray(1024)
        
        while self.running and self.connected:
            try:
                if not self.input_stream.available():
                    time.sleep(0.1)
                    continue
                    
                bytes_read = self.input_stream.read(buffer)
                if bytes_read > 0 and self.callback:
                    self.callback(bytes(buffer[:bytes_read]))
                    
            except Exception as e:
                print(f"Error in listen thread: {e}")
                self.disconnect()
                break

class AudioRecorder:
    def __init__(self, callback=None):
        self.callback = callback
        self.recording = False
        self.thread = None
        self.audio_record = None
        
    def start(self):
        if not ANDROID:
            print("Audio recording not available on this platform")
            return
            
        try:
            self.audio_record = AudioRecord(
                AudioRecord.getAudioSource(1),  # MIC
                SAMPLE_RATE,
                CHANNEL_CONFIG,
                AUDIO_FORMAT,
                BUFFER_SIZE
            )
            
            self.recording = True
            self.thread = threading.Thread(target=self._record)
            self.thread.daemon = True
            self.thread.start()
            
        except Exception as e:
            print(f"Audio recording error: {e}")
            
    def stop(self):
        self.recording = False
        if self.audio_record:
            try:
                self.audio_record.stop()
                self.audio_record.release()
            except:
                pass
            self.audio_record = None
            
    def _record(self):
        if not self.audio_record:
            return
            
        self.audio_record.startRecording()
        buffer = bytearray(BUFFER_SIZE)
        
        while self.recording and self.audio_record.getRecordingState() == AudioRecord.RECORDSTATE_RECORDING:
            try:
                bytes_read = self.audio_record.read(buffer, 0, len(buffer))
                if bytes_read > 0 and self.callback:
                    self.callback(bytes(buffer[:bytes_read]))
            except Exception as e:
                print(f"Recording error: {e}")
                break

class AudioPlayer:
    def __init__(self):
        self.audio_track = None
        self.playing = False
        
    def start(self):
        if not ANDROID:
            print("Audio playback not available on this platform")
            return
            
        try:
            buffer_size = AudioTrack.getMinBufferSize(
                SAMPLE_RATE,
                AudioFormat.CHANNEL_OUT_MONO,
                AUDIO_FORMAT
            )
            
            self.audio_track = AudioTrack(
                AudioManager.STREAM_VOICE_CALL,
                SAMPLE_RATE,
                AudioFormat.CHANNEL_OUT_MONO,
                AUDIO_FORMAT,
                buffer_size,
                AudioTrack.MODE_STREAM
            )
            
            self.audio_track.play()
            self.playing = True
            
        except Exception as e:
            print(f"Audio playback error: {e}")
            
    def stop(self):
        self.playing = False
        if self.audio_track:
            try:
                self.audio_track.stop()
                self.audio_track.release()
            except:
                pass
            self.audio_track = None
            
    def write(self, data):
        if self.audio_track and self.playing:
            try:
                self.audio_track.write(data, 0, len(data))
            except Exception as e:
                print(f"Error writing audio: {e}")
                self.stop()

class BluetoothVoiceCallApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bt_connection = BluetoothConnection()
        self.audio_recorder = AudioRecorder(callback=self.on_audio_data)
        self.audio_player = AudioPlayer()
        self.devices = {}
        self.connected_device = None
        self.device_name = f"VoiceCall-{str(int(time.time()))[-6:]}"
        
    def build(self):
        self.root = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        # Title
        title = Label(
            text='Bluetooth Voice Call',
            size_hint_y=0.1,
            font_size='24sp',
            bold=True
        )
        
        # Device info
        device_info = Label(
            text=f'Device: {self.device_name}',
            size_hint_y=0.1,
            font_size='16sp'
        )
        
        # Devices list
        devices_label = Label(
            text='Available Devices:',
            size_hint_y=0.1,
            font_size='16sp',
            halign='left',
            valign='middle'
        )
        devices_label.bind(size=devices_label.setter('text_size'))
        
        self.devices_list = ScrollView(size_hint=(1, 0.4))
        self.devices_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        self.devices_layout.bind(minimum_height=self.devices_layout.setter('height'))
        self.devices_list.add_widget(self.devices_layout)
        
        # Buttons
        btn_refresh = Button(
            text='Refresh Devices',
            size_hint_y=0.1,
            on_press=lambda x: self.discover_devices()
        )
        
        btn_call = Button(
            text='Start Call',
            size_hint_y=0.1,
            background_color=(0, 0.7, 0, 1),
            on_press=self.start_call
        )
        
        btn_end = Button(
            text='End Call',
            size_hint_y=0.1,
            background_color=(0.8, 0, 0, 1),
            disabled=True,
            on_press=self.end_call
        )
        
        # Status
        self.status_label = Label(
            text='Status: Ready',
            size_hint_y=0.1,
            font_size='16sp'
        )
        
        # Add widgets to root
        self.root.add_widget(title)
        self.root.add_widget(device_info)
        self.root.add_widget(devices_label)
        self.root.add_widget(self.devices_list)
        self.root.add_widget(btn_refresh)
        self.root.add_widget(btn_call)
        self.root.add_widget(btn_end)
        self.root.add_widget(self.status_label)
        
        # Store buttons for later reference
        self.btn_call = btn_call
        self.btn_end = btn_end
        
        # Start device discovery
        self.discover_devices()
        
        return self.root
        
    def discover_devices(self):
        if not ANDROID or not bluetooth_adapter:
            self.show_message("Bluetooth not available on this device")
            return
            
        if not bluetooth_adapter.isEnabled():
            self.show_message("Please enable Bluetooth and try again")
            return
            
        self.update_status("Discovering devices...")
        
        # Clear existing devices
        self.devices = {}
        self.devices_layout.clear_widgets()
        
        # Get bonded devices
        paired_devices = bluetooth_adapter.getBondedDevices().toArray()
        
        for device in paired_devices:
            if device.getName() and 'VoiceCall-' in device.getName():
                self.add_device(device)
                
        # Start discovery
        def discovery_callback(context, intent):
            action = intent.getAction()
            if action == BluetoothDevice.ACTION_FOUND:
                device = intent.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE)
                if device.getName() and 'VoiceCall-' in device.getName():
                    self.add_device(device)
        
        # Register broadcast receiver for device discovery
        from android import mActivity
        from jnius import PythonJavaClass, java_method, autoclass
        
        class DiscoveryReceiver(PythonJavaClass):
            __javainterfaces__ = ['android/content/BroadcastReceiver']
            __javacontext__ = 'app'
            
            @java_method('(Landroid/content/Context;Landroid/content/Intent;)V')
            def onReceive(self, context, intent):
                discovery_callback(context, intent)
        
        self.receiver = DiscoveryReceiver()
        
        # Create intent filter
        IntentFilter = autoclass('android.content.IntentFilter')
        intent_filter = IntentFilter()
        intent_filter.addAction(BluetoothDevice.ACTION_FOUND)
        
        # Register receiver
        mActivity.registerReceiver(self.receiver, intent_filter)
        
        # Start discovery
        bluetooth_adapter.startDiscovery()
        
        # Stop discovery after 10 seconds
        Clock.schedule_once(lambda dt: self.stop_discovery(), 10)
        
    def stop_discovery(self):
        if ANDROID and bluetooth_adapter:
            bluetooth_adapter.cancelDiscovery()
        self.update_status("Ready")
        
    def add_device(self, device):
        if device.getAddress() in self.devices:
            return
            
        self.devices[device.getAddress()] = device
        
        def create_device_button(device):
            btn = Button(
                text=f"{device.getName()} ({device.getAddress()})",
                size_hint_y=None,
                height=60,
                background_color=(0.2, 0.6, 1, 1)
            )
            btn.device_address = device.getAddress()
            btn.bind(on_press=self.on_device_selected)
            return btn
        
        self.devices_layout.add_widget(create_device_button(device))
        
    def on_device_selected(self, instance):
        self.selected_device = self.devices.get(instance.device_address)
        if self.selected_device:
            self.btn_call.disabled = False
            self.update_status(f"Selected: {self.selected_device.getName()}")
        
    def start_call(self, instance):
        if not hasattr(self, 'selected_device') or not self.selected_device:
            self.show_message("Please select a device first")
            return
            
        self.update_status(f"Connecting to {self.selected_device.getName()}...")
        
        def connect_thread():
            connected = self.bt_connection.connect(self.selected_device.getAddress())
            if connected:
                self.bt_connection.callback = self.on_audio_received
                self.start_audio()
                self.update_status(f"Connected to {self.selected_device.getName()}")
                self.btn_call.disabled = True
                self.btn_end.disabled = False
            else:
                self.update_status("Connection failed")
                self.show_message("Failed to connect to the selected device")
        
        threading.Thread(target=connect_thread, daemon=True).start()
        
    def end_call(self, instance):
        self.stop_audio()
        self.bt_connection.disconnect()
        self.update_status("Call ended")
        self.btn_call.disabled = False
        self.btn_end.disabled = True
        
    def start_audio(self):
        self.audio_player.start()
        self.audio_recorder.start()
        
    def stop_audio(self):
        self.audio_recorder.stop()
        self.audio_player.stop()
        
    def on_audio_data(self, data):
        if self.bt_connection.connected:
            self.bt_connection.send(data)
            
    def on_audio_received(self, data):
        self.audio_player.write(data)
        
    @mainthread
    def update_status(self, message):
        self.status_label.text = f"Status: {message}"
        
    @mainthread
    def show_message(self, message):
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        content.add_widget(Label(text=message))
        
        popup = Popup(
            title='Message',
            content=content,
            size_hint=(0.8, 0.3)
        )
        
        btn_ok = Button(text='OK', size_hint_y=0.4)
        btn_ok.bind(on_press=popup.dismiss)
        content.add_widget(btn_ok)
        
        popup.open()
        
    def on_stop(self):
        self.stop_audio()
        self.bt_connection.disconnect()
        
        # Unregister receiver if it exists
        if hasattr(self, 'receiver') and self.receiver and ANDROID:
            try:
                mActivity.unregisterReceiver(self.receiver)
            except:
                pass

class BluetoothVoiceCallApp:
    def __init__(self, root):
        self.root = root
        self.root.title('Bluetooth Voice Call')
        self.root.geometry('400x600')
        
        # Initialize Bluetooth and Audio
        self.bt_manager = BluetoothManager(
            on_device_found=self.on_device_found,
            on_connected=self.on_connected
        )
        self.audio_streamer = AudioStreamer(on_audio_data=self.send_audio_data)
        self.devices = {}
        self.current_call = None
        
        # Create UI
        self.setup_ui()
        
        # Start Bluetooth server for incoming connections
        self.bt_manager.start_server(on_client_connected=self.on_incoming_call)
        
        # Start device discovery
        self.bt_manager.start_discovery()
        
        # Schedule UI updates
        self.update_ui()
    
    def setup_ui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Device ID
        self.device_id_label = ttk.Label(
            main_frame,
            text=f'Your ID: {self.bt_manager.device_id}',
            font=('Arial', 12, 'bold')
        )
        self.device_id_label.pack(pady=10)
        
        # Devices list
        ttk.Label(main_frame, text='Nearby Devices:').pack(anchor='w', pady=5)
        
        self.devices_frame = ttk.Frame(main_frame)
        self.devices_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Call controls
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=10)
        
        self.call_button = ttk.Button(
            control_frame,
            text='Start Call',
            command=self.start_call,
            state=tk.DISABLED
        )
        self.call_button.pack(side=tk.LEFT, padx=5)
        
        self.end_call_button = ttk.Button(
            control_frame,
            text='End Call',
            command=self.end_call,
            state=tk.DISABLED
        )
        self.end_call_button.pack(side=tk.LEFT, padx=5)
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set('Status: Ready')
        
        status_bar = ttk.Label(
            main_frame,
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            anchor=tk.W,
            padding=5
        )
        status_bar.pack(fill=tk.X, side=tk.BOTTOM, pady=5)
        
        # Refresh button
        ttk.Button(
            main_frame,
            text='Refresh Devices',
            command=self.refresh_devices
        ).pack(pady=5)
    
    def on_device_found(self, device):
        if device['address'] not in self.devices:
            self.devices[device['address']] = device
            self.update_devices_list()
    
    def update_devices_list(self):
        # Clear existing widgets
        for widget in self.devices_frame.winfo_children():
            widget.destroy()
        
        # Add device buttons
        for addr, device in self.devices.items():
            btn = ttk.Button(
                self.devices_frame,
                text=f"{device.get('name', 'Unknown')} ({addr})",
                command=lambda a=addr: self.select_device(a)
            )
            btn.pack(fill=tk.X, pady=2)
            
            # Add last seen time
            ttk.Label(
                self.devices_frame,
                text=f"Last seen: {device.get('last_seen', 'Unknown')}",
                font=('Arial', 8)
            ).pack(anchor='w')
    
    def select_device(self, address):
        self.selected_device = address
        self.call_button.config(state=tk.NORMAL)
        self.status_var.set(f'Selected: {self.devices[address]["name"]}')
    
    def start_call(self):
        if hasattr(self, 'selected_device'):
            self.status_var.set(f'Calling {self.selected_device}...')
            if self.bt_manager.connect(self.selected_device):
                self.current_call = self.selected_device
                self.call_button.config(state=tk.DISABLED)
                self.end_call_button.config(state=tk.NORMAL)
                self.audio_streamer.start_recording()
                self.audio_streamer.start_playback()
                self.status_var.set(f'In call with {self.selected_device}')
            else:
                self.status_var.set('Failed to connect')
                messagebox.showerror("Error", "Failed to connect to the device")
    
    def end_call(self):
        self.audio_streamer.stop()
        self.bt_manager.disconnect()
        self.current_call = None
        self.call_button.config(state=tk.NORMAL)
        self.end_call_button.config(state=tk.DISABLED)
        self.status_var.set('Call ended')
    
    def on_incoming_call(self, address):
        def answer_call():
            popup.destroy()
            self.current_call = address
            self.audio_streamer.start_recording()
            self.audio_streamer.start_playback()
            self.call_button.config(state=tk.DISABLED)
            self.end_call_button.config(state=tk.NORMAL)
            self.status_var.set(f'In call with {address}')
        
        def reject_call():
            popup.destroy()
            self.status_var.set('Call rejected')
        
        popup = tk.Toplevel(self.root)
        popup.title('Incoming Call')
        popup.geometry('300x150')
        
        ttk.Label(popup, text=f'Incoming call from {address}').pack(pady=20)
        
        btn_frame = ttk.Frame(popup)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text='Answer', command=answer_call).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text='Reject', command=reject_call).pack(side=tk.LEFT, padx=10)
        
        popup.transient(self.root)
        popup.grab_set()
        self.root.wait_window(popup)
    
    def send_audio_data(self, data):
        if hasattr(self, 'current_call') and self.current_call:
            self.bt_manager.send_data({'type': 'audio', 'data': data.hex()})
    
    def on_connected(self, connected):
        if not connected:
            self.end_call(None)
    
    def update_ui(self):
        # Update device timestamps
        current_time = time.time()
        to_remove = []
        
        for addr, device in list(self.devices.items()):
            try:
                last_seen = time.mktime(time.strptime(
                    device.get('last_seen', '1970-01-01'), 
                    '%Y-%m-%dT%H:%M:%S.%f'
                ))
                if current_time - last_seen > 30:  # 30s timeout
                    to_remove.append(addr)
            except Exception as e:
                print(f"Error processing device {addr}: {e}")
                to_remove.append(addr)
        
        for addr in to_remove:
            if addr in self.devices:
                del self.devices[addr]
        
        if to_remove:
            self.update_devices_list()
        
        # Schedule next update
        self.root.after(1000, self.update_ui)
    
    def refresh_devices(self):
        """Refresh the list of nearby devices"""
        self.bt_manager.stop_discovery()
        self.devices.clear()
        self.update_devices_list()
        self.bt_manager.start_discovery()
        self.status_var.set('Refreshing devices...')
    
    def on_close(self):
        """Clean up resources when closing the app"""
        self.bt_manager.stop_discovery()
        self.audio_streamer.stop()
        self.bt_manager.disconnect()
        self.root.destroy()

def main():
    # Set up asyncio for Windows
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    # Create and run the application
    root = tk.Tk()
    app = BluetoothVoiceCallApp(root)
    
    # Set up window close handler
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    
    # Start the main loop
    root.mainloop()

if __name__ == '__main__':
    main()
