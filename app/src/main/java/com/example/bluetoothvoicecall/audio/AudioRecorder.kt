package com.example.bluetoothvoicecall.audio

import android.media.AudioFormat
import android.media.AudioRecord
import android.media.AudioTrack
import android.media.MediaRecorder
import android.util.Log
import java.io.ByteArrayOutputStream
import java.io.IOException

class AudioRecorder {
    private var isRecording = false
    private var audioRecord: AudioRecord? = null
    private var audioTrack: AudioTrack? = null
    private var recordingThread: Thread? = null
    private var playbackThread: Thread? = null
    private var audioDataListener: ((ByteArray) -> Unit)? = null

    // Audio configuration
    private val sampleRate = 44100 // 44.1kHz
    private val channelConfig = AudioFormat.CHANNEL_IN_MONO
    private val audioFormat = AudioFormat.ENCODING_PCM_16BIT
    private val minBufferSize = AudioRecord.getMinBufferSize(
        sampleRate,
        channelConfig,
        audioFormat
    )

    fun startRecording(): Boolean {
        if (isRecording) return false

        // Check for recording permission
        if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.M) {
            if (android.media.AudioRecord.recordState == android.media.AudioRecord.STATE_UNINITIALIZED) {
                return false
            }
        }

        audioRecord = AudioRecord(
            MediaRecorder.AudioSource.MIC,
            sampleRate,
            channelConfig,
            audioFormat,
            minBufferSize * 2
        )

        try {
            audioRecord?.startRecording()
            isRecording = true
            startRecordingThread()
            return true
        } catch (e: IllegalStateException) {
            Log.e("AudioRecorder", "Failed to start recording", e)
            return false
        }
    }

    fun stopRecording() {
        isRecording = false
        audioRecord?.stop()
        audioRecord?.release()
        audioRecord = null
        recordingThread = null
    }

    fun playAudio(audioData: ByteArray) {
        stopPlayback()

        audioTrack = AudioTrack(
            android.media.AudioManager.STREAM_VOICE_CALL,
            sampleRate,
            AudioFormat.CHANNEL_OUT_MONO,
            audioFormat,
            audioData.size,
            AudioTrack.MODE_STREAM
        )

        audioTrack?.play()
        playbackThread = Thread {
            try {
                audioTrack?.write(audioData, 0, audioData.size)
            } catch (e: Exception) {
                Log.e("AudioRecorder", "Error playing audio", e)
            }
        }.also { it.start() }
    }

    fun stopPlayback() {
        audioTrack?.apply {
            stop()
            release()
        }
        audioTrack = null
        playbackThread = null
    }

    fun setOnAudioDataListener(listener: (ByteArray) -> Unit) {
        audioDataListener = listener
    }

    private fun startRecordingThread() {
        recordingThread = Thread({
            val buffer = ByteArray(minBufferSize)
            val outputStream = ByteArrayOutputStream()

            while (isRecording) {
                val bytesRead = audioRecord?.read(buffer, 0, buffer.size) ?: -1
                if (bytesRead > 0) {
                    // Process audio data
                    audioDataListener?.invoke(buffer.copyOf(bytesRead))
                    outputStream.write(buffer, 0, bytesRead)
                }
            }

            // Cleanup
            try {
                outputStream.close()
            } catch (e: IOException) {
                Log.e("AudioRecorder", "Error closing output stream", e)
            }
        }, "AudioRecorder Thread").also { it.start() }
    }

    fun release() {
        isRecording = false
        stopRecording()
        stopPlayback()
    }
}
