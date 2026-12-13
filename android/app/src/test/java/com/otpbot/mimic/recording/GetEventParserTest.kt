package com.otpbot.mimic.recording

import org.junit.Assert.assertEquals
import org.junit.Test
import java.util.Locale

class GetEventParserTest {
    private val device = GetEventParser.TouchDevice(
        path = "/dev/input/event2",
        name = "sec_touchscreen",
        xMin = 0,
        xMax = 1079,
        yMin = 0,
        yMax = 2399,
    )
    private val screen = ScreenSize(1080, 2400)

    private fun line(time: Double, type: Int, code: Int, value: Int): String =
        String.format(Locale.US, "[  %.6f] %04x %04x %08x", time, type, code, value)

    private fun tap(parser: GetEventParser, start: Double, x: Int, y: Int) {
        parser.feed(line(start, 3, 0x2f, 0))
        parser.feed(line(start, 3, 0x39, 10))
        parser.feed(line(start + 0.010, 3, 0x35, x))
        parser.feed(line(start + 0.010, 3, 0x36, y))
        parser.feed(line(start + 0.010, 0, 0, 0))
        parser.feed(line(start + 0.020, 3, 0x39, -1))
        parser.feed(line(start + 0.020, 0, 0, 0))
    }

    @Test
    fun parsesTrackingIdAsSignedValue() {
        val raw = GetEventParser.parseEventLine("[  1.000000] 0003 0039 ffffffff")
        requireNotNull(raw)
        assertEquals(3, raw.type)
        assertEquals(0x39, raw.code)
        assertEquals(-1, raw.value)
    }

    @Test
    fun parsesTouchDeviceAndScreenSize() {
        val text = """
            add device 1: /dev/input/event2
              name:     "sec_touchscreen"
              events:
                ABS (0003): ABS_MT_POSITION_X     : value 0, min 0, max 1079, fuzz 0, flat 0, resolution 0
                ABS (0003): ABS_MT_POSITION_Y     : value 0, min 0, max 2399, fuzz 0, flat 0, resolution 0
        """.trimIndent()

        assertEquals(device, GetEventParser.parseTouchDevice(text))
        assertEquals(ScreenSize(1080, 2400), GetEventParser.parseScreenSize("Physical size: 1080x2400"))
        assertEquals(
            ScreenSize(720, 1600),
            GetEventParser.parseScreenSize("Physical size: 1080x2400\nOverride size: 720x1600"),
        )
    }

    @Test
    fun recordsTwoTapsWithAbsoluteTimes() {
        val events = mutableListOf<RecordedEvent>()
        val parser = GetEventParser(device, screen) { events.add(it) }

        tap(parser, 1.000, 0x216, 0x4B0)
        tap(parser, 1.520, 0x10, 0x20)

        assertEquals(4, events.size)
        val firstDown = events[0] as RecordedEvent.TouchDown
        val firstUp = events[1] as RecordedEvent.TouchUp
        val secondDown = events[2] as RecordedEvent.TouchDown
        assertEquals(534f, firstDown.x)
        assertEquals(1200f, firstDown.y)
        assertEquals(0L, firstDown.time)
        assertEquals(20L, firstUp.time)
        assertEquals(16f, secondDown.x)
        assertEquals(32f, secondDown.y)
        assertEquals(520L, secondDown.time)
    }

    @Test
    fun recordsSwipePath() {
        val events = mutableListOf<RecordedEvent>()
        val parser = GetEventParser(device, screen) { events.add(it) }

        parser.feed(line(1.000, 3, 0x2f, 0))
        parser.feed(line(1.000, 3, 0x39, 10))
        parser.feed(line(1.010, 3, 0x35, 100))
        parser.feed(line(1.010, 3, 0x36, 200))
        parser.feed(line(1.010, 0, 0, 0))
        parser.feed(line(1.100, 3, 0x35, 200))
        parser.feed(line(1.100, 3, 0x36, 300))
        parser.feed(line(1.100, 0, 0, 0))
        parser.feed(line(1.200, 3, 0x39, -1))
        parser.feed(line(1.200, 0, 0, 0))

        assertEquals(3, events.size)
        val down = events[0] as RecordedEvent.TouchDown
        val move = events[1] as RecordedEvent.Move
        val up = events[2] as RecordedEvent.TouchUp
        assertEquals(100f, down.x)
        assertEquals(200f, down.y)
        assertEquals(200f, move.x)
        assertEquals(300f, move.y)
        assertEquals(200f, up.x)
        assertEquals(300f, up.y)
        assertEquals(0L, down.time)
        assertEquals(100L, move.time)
        assertEquals(200L, up.time)
    }
}
