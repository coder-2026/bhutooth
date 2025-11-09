import pyaudio
import numpy as np
from threading import Thread, Event
import time

class AudioStreamer:
    def __init__(self, on_audio_data=None):
        self.audio = pyaudio.PyAudio()
        self.stream_in = None
        self.stream_out = None
        self.recording = Event()
        self.playing = Event()
        self.on_audio_data = on_audio_data
        self.format = pyaudio.paInt16
        self.channels = 1
        self.rate = 44100
        self.chunk = 1024
        
    def start_recording(self):
        """Start recording audio and send it to the callback"""
        def record():
            self.stream_in = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.rate,
                input=True,
                frames_per_buffer=self.chunk
            )
            
            self.recording.set()
            while self.recording.is_set():
                try:
                    data = self.stream_in.read(self.chunk, exception_on_overflow=False)
                    if self.on_audio_data:
                        self.on_audio_data(data)
                except Exception as e:
                    print(f"Recording error: {e}")
                    break
            
            self.stream_in.stop_stream()
            self.stream_in.close()
            self.stream_in = None
        
        if not self.recording.is_set():
            Thread(target=record, daemon=True).start()
    
    def start_playback(self):
        """Start playing received audio data"""
        def play():
            self.stream_out = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.rate,
                output=True,
                frames_per_buffer=self.chunk
            )
            
            self.playing.set()
            while self.playing.is_set():
                if hasattr(self, 'audio_buffer') and self.audio_buffer:
                    try:
                        self.stream_out.write(self.audio_buffer.pop(0), self.chunk)
                    except Exception as e:
                        print(f"Playback error: {e}")
                        break
                else:
                    time.sleep(0.01)
            
            self.stream_out.stop_stream()
            self.stream_out.close()
            self.stream_out = None
        
        if not self.playing.is_set():
            if not hasattr(self, 'audio_buffer'):
                self.audio_buffer = []
            Thread(target=play, daemon=True).start()
    
    def add_audio_data(self, data):
        """Add audio data to the playback buffer"""
        if not hasattr(self, 'audio_buffer'):
            self.audio_buffer = []
        self.audio_buffer.append(data)
        # Keep buffer size reasonable
        if len(self.audio_buffer) > 10:
            self.audio_buffer.pop(0)
    
    def stop(self):
        """Stop all audio streams"""
        self.recording.clear()
        self.playing.clear()
        time.sleep(0.1)  # Give threads time to stop
        
        if self.stream_in:
            self.stream_in.stop_stream()
            self.stream_in.close()
            self.stream_in = None
            
        if self.stream_out:
            self.stream_out.stop_stream()
            self.stream_out.close()
            self.stream_out = None
    
    def __del__(self):
        self.stop()
        self.audio.terminate()
