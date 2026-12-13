package com.otpbot.mimic

import android.content.Context
import android.graphics.Rect
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.util.Log
import android.view.MotionEvent
import com.otpbot.mimic.accessibility.MimicAccessibilityService
import com.otpbot.mimic.floating.FloatingControlsService
import com.otpbot.mimic.recording.GesturePlayer
import com.otpbot.mimic.recording.Recording
import com.otpbot.mimic.recording.RecordingRepository
import com.otpbot.mimic.recording.RecordingSummary
import com.otpbot.mimic.recording.RecordedEvent
import com.otpbot.mimic.recording.ScreenSize
import com.otpbot.mimic.recording.ShellTouchRecorder
import com.otpbot.mimic.recording.TouchRecorder
import com.otpbot.mimic.shell.ShellAccess
import com.otpbot.mimic.shell.ShellMode
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs

/** Estado exibido pela interface e pelos controles flutuantes. */
sealed interface MimicStatus {
    data object Idle : MimicStatus
    data class Recording(val startedAt: Long) : MimicStatus
    data class Playing(val name: String, val eventCount: Int) : MimicStatus
}

/** Ponto único de gravação/reprodução compartilhado por todas as telas. */
object MimicRuntime {
    private const val MAX_ACTION_MS = 10 * 60 * 1000L

    private lateinit var appContext: Context
    private lateinit var repository: RecordingRepository

    private val _status = MutableStateFlow<MimicStatus>(MimicStatus.Idle)
    val status: StateFlow<MimicStatus> = _status.asStateFlow()

    private val _recordings = MutableStateFlow<List<RecordingSummary>>(emptyList())
    val recordings: StateFlow<List<RecordingSummary>> = _recordings.asStateFlow()

    private val _selectedRecording = MutableStateFlow<RecordingSummary?>(null)
    val selectedRecording: StateFlow<RecordingSummary?> = _selectedRecording.asStateFlow()

    private val _eventCount = MutableStateFlow(0)
    val eventCount: StateFlow<Int> = _eventCount.asStateFlow()

    private val _accessibilityConnected = MutableStateFlow(false)
    val accessibilityConnected: StateFlow<Boolean> = _accessibilityConnected.asStateFlow()

    private val collected = mutableListOf<RecordedEvent>()
    private var touchRecorder: TouchRecorder? = null
    private var shellRecorder: ShellTouchRecorder? = null
    private var player: GesturePlayer? = null
    private var recordingName = ""
    private var recordingScreen = ScreenSize(0, 0)

    private val watchdog = Handler(Looper.getMainLooper())
    private val stopRecordingTask = Runnable {
        if (touchRecorder != null || shellRecorder != null) stopRecording()
    }
    private val stopPlayingTask = Runnable { stopPlayback() }

    fun init(context: Context) {
        if (::repository.isInitialized) return
        appContext = context.applicationContext
        repository = RecordingRepository(appContext)
        refreshRecordings()
    }

    fun defaultRecordingName(): String =
        "Gravação " + SimpleDateFormat("dd/MM HH:mm", Locale.getDefault()).format(Date())

    fun refreshRecordings() {
        if (!::repository.isInitialized) return
        _recordings.value = repository.list()
    }

    fun selectRecording(summary: RecordingSummary?) {
        _selectedRecording.value = summary
    }

    fun startRecording(name: String): Boolean {
        if (_status.value !is MimicStatus.Idle) return false

        val useAccessibility = Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE &&
            MimicAccessibilityService.isConnected
        if (!useAccessibility && ShellAccess.mode.value == ShellMode.NONE) return false

        val metrics = MimicAccessibilityService.instance?.resources?.displayMetrics
            ?: appContext.resources.displayMetrics
        recordingScreen = ScreenSize(metrics.widthPixels, metrics.heightPixels)
        recordingName = name.trim().ifBlank { defaultRecordingName() }
        collected.clear()
        _eventCount.value = 0

        if (useAccessibility) {
            MimicAccessibilityService.instance?.setMotionEventCapture(true)
            val recorder = TouchRecorder { event -> collect(event) }
            recorder.start()
            touchRecorder = recorder
        } else {
            val recorder = ShellTouchRecorder(
                { event -> collect(event) },
                { message -> Log.w("MimicShellRecorder", message) },
            )
            try {
                recorder.start()
            } catch (_: Exception) {
                return false
            }
            shellRecorder = recorder
            recordingScreen = recorder.screen
        }

        _status.value = MimicStatus.Recording(System.currentTimeMillis())
        watchdog.removeCallbacks(stopRecordingTask)
        watchdog.postDelayed(stopRecordingTask, MAX_ACTION_MS)
        return true
    }

    fun stopRecording() {
        if (touchRecorder == null && shellRecorder == null) return
        watchdog.removeCallbacks(stopRecordingTask)
        touchRecorder?.stop()
        touchRecorder = null
        shellRecorder?.stop()
        shellRecorder = null
        MimicAccessibilityService.instance?.setMotionEventCapture(false)

        val events = synchronized(collected) {
            val copy = collected.toList()
            collected.clear()
            trimTrailingTap(copy)
        }
        if (events.isNotEmpty()) {
            val saved = runCatching {
                repository.save(Recording(recordingName, recordingScreen, events))
            }.getOrNull()
            if (saved != null) _selectedRecording.value = saved
        }
        _eventCount.value = 0
        _status.value = MimicStatus.Idle
        refreshRecordings()
    }

    private fun collect(event: RecordedEvent) {
        synchronized(collected) { collected.add(event) }
        _eventCount.value = synchronized(collected) { collected.size }
    }

    fun play(summary: RecordingSummary): Boolean {
        if (_status.value !is MimicStatus.Idle) return false
        val service = MimicAccessibilityService.instance ?: return false
        val recording = repository.load(summary.fileName) ?: return false
        if (recording.events.none { it is RecordedEvent.TouchDown }) return false

        _selectedRecording.value = summary
        val gesturePlayer = GesturePlayer(service, recording) { onPlaybackFinished() }
        player = gesturePlayer
        _status.value = MimicStatus.Playing(recording.name, recording.events.size)
        watchdog.removeCallbacks(stopPlayingTask)
        watchdog.postDelayed(stopPlayingTask, MAX_ACTION_MS)
        gesturePlayer.start()
        return true
    }

    fun playSelected(): Boolean {
        val summary = _selectedRecording.value ?: _recordings.value.firstOrNull() ?: return false
        return play(summary)
    }

    fun stopPlayback() {
        watchdog.removeCallbacks(stopPlayingTask)
        player?.stop()
        player = null
        if (_status.value is MimicStatus.Playing) {
            _status.value = MimicStatus.Idle
        }
    }

    fun stopEverything() {
        if (touchRecorder != null || shellRecorder != null) stopRecording()
        stopPlayback()
    }

    fun delete(summary: RecordingSummary): Boolean {
        if (_selectedRecording.value?.fileName == summary.fileName) {
            stopPlayback()
            _selectedRecording.value = null
        }
        val deleted = repository.delete(summary.fileName)
        refreshRecordings()
        return deleted
    }

    fun onMotionEvent(event: MotionEvent) {
        touchRecorder?.onMotionEvent(event)
    }

    fun onAccessibilityConnected() {
        _accessibilityConnected.value = true
    }

    fun onAccessibilityDisconnected() {
        _accessibilityConnected.value = false
        if (touchRecorder != null || player != null) stopEverything()
    }

    private fun onPlaybackFinished() {
        watchdog.removeCallbacks(stopPlayingTask)
        player = null
        _status.value = MimicStatus.Idle
    }

    /** Remove o toque no botão "Parar" dos controles flutuantes. */
    private fun trimTrailingTap(events: List<RecordedEvent>): List<RecordedEvent> {
        val up = events.lastOrNull() as? RecordedEvent.TouchUp ?: return events
        val bounds = FloatingControlsService.panelBounds.value ?: return events
        val panelHit = Rect(bounds).apply { inset(-24, -24) }
        if (!panelHit.contains(up.x.toInt(), up.y.toInt())) return events
        val downIndex = events.indexOfLast {
            it is RecordedEvent.TouchDown && it.pointer == up.pointer && it.time <= up.time
        }
        if (downIndex < 0) return events
        val down = events[downIndex] as RecordedEvent.TouchDown
        val duration = up.time - down.time
        val distance = abs(up.x - down.x) + abs(up.y - down.y)
        return if (duration <= 350 && distance <= 30f) {
            events.subList(0, downIndex).toList()
        } else {
            events
        }
    }
}
