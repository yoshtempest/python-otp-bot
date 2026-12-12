package com.otpbot.mimic.recording

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.graphics.Path
import android.graphics.PointF
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import com.otpbot.mimic.accessibility.MimicAccessibilityService

/** Reconstrói gestos a partir dos eventos gravados e os envia ao serviço. */
class GesturePlayer(
    private val service: MimicAccessibilityService,
    private val recording: Recording,
    private val onFinished: () -> Unit,
) {
    private data class PointerTrack(
        val pointer: Int,
        val downTime: Long,
        var upTime: Long,
        val points: MutableList<PointF>,
    )

    private data class PlaybackGesture(
        val startTime: Long,
        val gesture: GestureDescription,
    )

    private val handler = Handler(Looper.getMainLooper())
    private var stopped = false
    private var queue: List<PlaybackGesture> = emptyList()
    private var index = 0
    private var playbackStart = 0L

    fun start() {
        queue = buildGestures(recording.events)
        if (queue.isEmpty()) {
            onFinished()
            return
        }
        stopped = false
        index = 0
        playbackStart = SystemClock.uptimeMillis()
        dispatchNext()
    }

    fun stop() {
        stopped = true
        handler.removeCallbacksAndMessages(null)
    }

    private fun dispatchNext() {
        if (stopped) return
        if (index >= queue.size) {
            onFinished()
            return
        }
        val item = queue[index++]
        val elapsed = SystemClock.uptimeMillis() - playbackStart
        val delay = (item.startTime - elapsed).coerceAtLeast(0L)
        handler.postDelayed({
            if (stopped) return@postDelayed
            val accepted = service.dispatchMimicGesture(
                item.gesture,
                object : AccessibilityService.GestureResultCallback() {
                    override fun onCompleted(gestureDescription: GestureDescription?) {
                        dispatchNext()
                    }

                    override fun onCancelled(gestureDescription: GestureDescription?) {
                        dispatchNext()
                    }
                },
            )
            if (!accepted) handler.post { dispatchNext() }
        }, delay)
    }

    private fun buildGestures(events: List<RecordedEvent>): List<PlaybackGesture> {
        val active = mutableMapOf<Int, PointerTrack>()
        val finished = mutableListOf<PointerTrack>()

        for (event in events) {
            when (event) {
                is RecordedEvent.TouchDown -> {
                    active[event.pointer] = PointerTrack(
                        pointer = event.pointer,
                        downTime = event.time,
                        upTime = event.time,
                        points = mutableListOf(PointF(event.x, event.y)),
                    )
                }

                is RecordedEvent.Move -> {
                    active[event.pointer]?.let { track ->
                        track.points.add(PointF(event.x, event.y))
                        track.upTime = event.time
                    }
                }

                is RecordedEvent.TouchUp -> {
                    val track = active.remove(event.pointer)
                    if (track != null) {
                        track.points.add(PointF(event.x, event.y))
                        track.upTime = event.time
                        finished.add(track)
                    }
                }
            }
        }

        val lastTime = events.lastOrNull()?.time ?: 0L
        active.values.forEach { track ->
            track.upTime = maxOf(track.upTime, lastTime)
            finished.add(track)
        }

        if (finished.isEmpty()) return emptyList()

        val groups = mutableListOf<MutableList<PointerTrack>>()
        for (track in finished.sortedBy { it.downTime }) {
            val current = groups.lastOrNull()
            if (current == null || track.downTime > current.maxOf { it.upTime }) {
                groups.add(mutableListOf(track))
            } else {
                current.add(track)
            }
        }

        return groups.mapNotNull { group -> groupToPlayback(group) }
    }

    private fun groupToPlayback(group: List<PointerTrack>): PlaybackGesture? {
        val start = group.minOf { it.downTime }
        val maxDuration = GestureDescription.getMaxGestureDuration()
        val strokes = group
            .sortedBy { it.downTime }
            .take(GestureDescription.getMaxStrokeCount())
            .mapNotNull { track ->
                val startOffset = (track.downTime - start).coerceAtLeast(0L)
                val available = (maxDuration - startOffset).coerceAtLeast(1L)
                val duration = (track.upTime - track.downTime)
                    .coerceAtLeast(1L)
                    .coerceAtMost(available)
                val first = track.points.first()
                val path = Path().apply {
                    moveTo(first.x, first.y)
                    track.points.drop(1).forEach { lineTo(it.x, it.y) }
                    if (track.points.size == 1) lineTo(first.x, first.y)
                }
                runCatching {
                    GestureDescription.StrokeDescription(path, startOffset, duration)
                }.getOrNull()
            }

        if (strokes.isEmpty()) return null

        val gesture = GestureDescription.Builder().apply {
            strokes.forEach { addStroke(it) }
        }.build()
        return PlaybackGesture(start, gesture)
    }
}
