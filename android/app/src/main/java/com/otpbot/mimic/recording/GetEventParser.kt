package com.otpbot.mimic.recording

import kotlin.math.roundToLong

/**
 * Interpreta a saída de `getevent -t` e a transforma em eventos de toque.
 *
 * É puro Kotlin (sem Android) para poder ser testado na JVM.
 */
class GetEventParser(
    private val device: TouchDevice,
    private val screen: ScreenSize,
    private val onEvent: (RecordedEvent) -> Unit,
) {
    data class TouchDevice(
        val path: String,
        val name: String,
        val xMin: Int,
        val xMax: Int,
        val yMin: Int,
        val yMax: Int,
    )

    data class RawEvent(
        val time: Double,
        val type: Int,
        val code: Int,
        val value: Int,
    )

    private class SlotState(
        val start: Double,
        var x0: Int?,
        var y0: Int?,
    ) {
        var x: Int? = x0
        var y: Int? = y0
        var downSent: Boolean = false
        var moved: Boolean = false
    }

    private val slots = mutableMapOf<Int, SlotState>()
    private val lastPosition = mutableMapOf<Int, Pair<Int?, Int?>>()
    private var currentSlot = 0
    private var origin: Double? = null
    private var lastTimestamp = 0.0

    @Synchronized
    fun feed(line: String) {
        val raw = parseEventLine(line) ?: return
        lastTimestamp = raw.time
        if (origin == null) origin = raw.time

        when (raw.type) {
            EV_ABS -> when (raw.code) {
                ABS_MT_SLOT -> currentSlot = raw.value

                ABS_MT_TRACKING_ID -> {
                    if (raw.value == TRACKING_NONE) {
                        finishSlot(currentSlot, raw.time)
                    } else {
                        val previous = lastPosition[currentSlot] ?: (null to null)
                        val slot = SlotState(raw.time, previous.first, previous.second)
                        slots[currentSlot] = slot
                        if (slot.x != null && slot.y != null) {
                            sendDown(currentSlot, slot)
                        }
                    }
                }

                ABS_MT_POSITION_X, ABS_X -> {
                    val (_, y) = lastPosition[currentSlot] ?: (null to null)
                    lastPosition[currentSlot] = raw.value to y
                    slots[currentSlot]?.let { slot ->
                        slot.x = raw.value
                        updateSlot(currentSlot, slot, raw.time)
                    }
                }

                ABS_MT_POSITION_Y, ABS_Y -> {
                    val (x, _) = lastPosition[currentSlot] ?: (null to null)
                    lastPosition[currentSlot] = x to raw.value
                    slots[currentSlot]?.let { slot ->
                        slot.y = raw.value
                        updateSlot(currentSlot, slot, raw.time)
                    }
                }
            }

            EV_KEY -> if (raw.code == BTN_TOUCH) {
                if (raw.value == 0) {
                    for (slot in slots.keys.toList()) {
                        finishSlot(slot, raw.time)
                    }
                } else if (slots.isEmpty()) {
                    val previous = lastPosition[0] ?: (null to null)
                    slots[0] = SlotState(raw.time, previous.first, previous.second)
                }
            }

            EV_SYN -> if (raw.code == SYN_REPORT) flushMoves(raw.time)
        }
    }

    @Synchronized
    fun finish() {
        for (slot in slots.keys.toList()) {
            finishSlot(slot, lastTimestamp)
        }
    }

    private fun updateSlot(slotId: Int, slot: SlotState, timestamp: Double) {
        if (!slot.downSent) {
            sendDown(slotId, slot)
            return
        }
        slot.moved = true
    }

    private fun flushMoves(timestamp: Double) {
        for ((slotId, slot) in slots) {
            if (!slot.downSent || !slot.moved) continue
            val x = slot.x ?: continue
            val y = slot.y ?: continue
            val point = mapPoint(x, y) ?: continue
            slot.moved = false
            onEvent(RecordedEvent.Move(slotId, point.first, point.second, relative(timestamp)))
        }
    }

    private fun sendDown(slotId: Int, slot: SlotState) {
        if (slot.downSent) return
        val x = slot.x ?: return
        val y = slot.y ?: return
        val point = mapPoint(x, y) ?: return
        slot.x0 = slot.x0 ?: x
        slot.y0 = slot.y0 ?: y
        slot.downSent = true
        onEvent(RecordedEvent.TouchDown(slotId, point.first, point.second, relative(slot.start)))
    }

    private fun finishSlot(slotId: Int, timestamp: Double) {
        val slot = slots.remove(slotId) ?: return
        lastPosition.remove(slotId)
        if (!slot.downSent) sendDown(slotId, slot)
        if (!slot.downSent) return
        val x = slot.x ?: slot.x0 ?: return
        val y = slot.y ?: slot.y0 ?: return
        val point = mapPoint(x, y) ?: return
        onEvent(RecordedEvent.TouchUp(slotId, point.first, point.second, relative(timestamp)))
    }

    private fun mapPoint(x: Int, y: Int): Pair<Float, Float>? {
        return Pair(
            mapCoordinate(x, device.xMin, device.xMax, screen.width).toFloat(),
            mapCoordinate(y, device.yMin, device.yMax, screen.height).toFloat(),
        )
    }

    private fun relative(timestamp: Double): Long {
        val base = origin ?: timestamp.also { origin = it }
        return ((timestamp - base) * 1000).roundToLong().coerceAtLeast(0L)
    }

    companion object {
        const val EV_SYN = 0
        const val EV_KEY = 1
        const val EV_ABS = 3
        const val SYN_REPORT = 0
        const val ABS_X = 0
        const val ABS_Y = 1
        const val ABS_MT_SLOT = 0x2F
        const val ABS_MT_POSITION_X = 0x35
        const val ABS_MT_POSITION_Y = 0x36
        const val ABS_MT_TRACKING_ID = 0x39
        const val BTN_TOUCH = 0x14A
        const val TRACKING_NONE = -1

        val EVENT_LINE = Regex(
            "^\\[\\s*(\\d+\\.\\d+)\\]\\s+([0-9a-fA-F]+)\\s+([0-9a-fA-F]+)\\s+([0-9a-fA-F]+)\\s*$",
        )
        val DEVICE_LINE = Regex("add device \\d+:\\s+(/dev/input/event\\d+)")
        val NAME_LINE = Regex("name:\\s+\"(.*)\"")
        val X_RANGE = Regex(
            "ABS_MT_POSITION_X\\s*:\\s*value\\s+-?\\d+,\\s*min\\s+(-?\\d+),\\s*max\\s+(-?\\d+)",
        )
        val Y_RANGE = Regex(
            "ABS_MT_POSITION_Y\\s*:\\s*value\\s+-?\\d+,\\s*min\\s+(-?\\d+),\\s*max\\s+(-?\\d+)",
        )
        val OVERRIDE_SIZE = Regex("Override size:\\s*(\\d+)x(\\d+)")
        val PHYSICAL_SIZE = Regex("Physical size:\\s*(\\d+)x(\\d+)")

        fun parseEventLine(line: String): RawEvent? {
            val match = EVENT_LINE.matchEntire(line.trim()) ?: return null
            return RawEvent(
                time = match.groupValues[1].toDouble(),
                type = match.groupValues[2].toLong(16).toInt(),
                code = match.groupValues[3].toLong(16).toInt(),
                value = match.groupValues[4].toLong(16).toInt(),
            )
        }

        fun parseTouchDevice(text: String): TouchDevice? {
            val devices = mutableListOf<TouchDevice>()
            var path: String? = null
            var name = ""
            var xRange: Pair<Int, Int>? = null
            var yRange: Pair<Int, Int>? = null

            fun flush() {
                val current = path
                val x = xRange
                val y = yRange
                if (current != null && x != null && y != null) {
                    devices.add(TouchDevice(current, name, x.first, x.second, y.first, y.second))
                }
            }

            for (line in text.lines()) {
                val deviceMatch = DEVICE_LINE.find(line)
                if (deviceMatch != null) {
                    flush()
                    path = deviceMatch.groupValues[1]
                    name = ""
                    xRange = null
                    yRange = null
                    continue
                }
                if (path == null) continue
                NAME_LINE.find(line)?.let { name = it.groupValues[1] }
                X_RANGE.find(line)?.let { xRange = it.groupValues[1].toInt() to it.groupValues[2].toInt() }
                Y_RANGE.find(line)?.let { yRange = it.groupValues[1].toInt() to it.groupValues[2].toInt() }
            }
            flush()

            return devices.firstOrNull { it.name.contains("touch", ignoreCase = true) }
                ?: devices.firstOrNull()
        }

        fun parseScreenSize(text: String): ScreenSize {
            val match = OVERRIDE_SIZE.find(text)
                ?: PHYSICAL_SIZE.find(text)
                ?: throw IllegalArgumentException("Resolução da tela não encontrada.")
            return ScreenSize(match.groupValues[1].toInt(), match.groupValues[2].toInt())
        }

        fun mapCoordinate(value: Int, low: Int, high: Int, size: Int): Int {
            if (high <= low || size <= 1) return 0
            val ratio = (value - low).toDouble() / (high - low)
            return (ratio * (size - 1)).toInt().coerceIn(0, size - 1)
        }
    }
}
