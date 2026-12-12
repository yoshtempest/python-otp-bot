package com.otpbot.mimic.recording

import android.view.MotionEvent

/** Converte MotionEvents do AccessibilityService em eventos serializáveis. */
class TouchRecorder(
    private val onEvent: (RecordedEvent) -> Unit,
) {
    private var recording = false
    private var startTime = 0L

    fun start() {
        startTime = 0L
        recording = true
    }

    fun stop() {
        recording = false
    }

    fun onMotionEvent(event: MotionEvent) {
        if (!recording) return
        if (startTime == 0L) startTime = event.eventTime

        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN,
            MotionEvent.ACTION_POINTER_DOWN -> {
                val index = event.actionIndex
                emitDown(event, index, event.eventTime)
            }

            MotionEvent.ACTION_MOVE -> {
                for (history in 0 until event.historySize) {
                    val time = event.getHistoricalEventTime(history)
                    for (index in 0 until event.pointerCount) {
                        emitMove(
                            event,
                            index,
                            time,
                            event.getHistoricalX(index, history),
                            event.getHistoricalY(index, history),
                        )
                    }
                }
                for (index in 0 until event.pointerCount) {
                    emitMove(event, index, event.eventTime, event.getX(index), event.getY(index))
                }
            }

            MotionEvent.ACTION_UP,
            MotionEvent.ACTION_POINTER_UP -> {
                val index = event.actionIndex
                emitUp(event, index, event.eventTime)
            }

            MotionEvent.ACTION_CANCEL -> {
                for (index in 0 until event.pointerCount) {
                    emitUp(event, index, event.eventTime)
                }
            }
        }
    }

    private fun relative(time: Long): Long = (time - startTime).coerceAtLeast(0L)

    private fun emitDown(event: MotionEvent, index: Int, time: Long) {
        onEvent(
            RecordedEvent.TouchDown(
                pointer = event.getPointerId(index),
                x = event.getX(index),
                y = event.getY(index),
                time = relative(time),
            ),
        )
    }

    private fun emitMove(
        event: MotionEvent,
        index: Int,
        time: Long,
        x: Float,
        y: Float,
    ) {
        onEvent(
            RecordedEvent.Move(
                pointer = event.getPointerId(index),
                x = x,
                y = y,
                time = relative(time),
            ),
        )
    }

    private fun emitUp(event: MotionEvent, index: Int, time: Long) {
        onEvent(
            RecordedEvent.TouchUp(
                pointer = event.getPointerId(index),
                x = event.getX(index),
                y = event.getY(index),
                time = relative(time),
            ),
        )
    }
}
