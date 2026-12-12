package com.otpbot.mimic.recording

/** Resolução usada quando a gravação foi feita. */
data class ScreenSize(
    val width: Int,
    val height: Int,
)

/** Um evento físico de toque, com tempo relativo ao início da gravação (ms). */
sealed interface RecordedEvent {
    val pointer: Int
    val x: Float
    val y: Float
    val time: Long
    val type: String

    data class TouchDown(
        override val pointer: Int,
        override val x: Float,
        override val y: Float,
        override val time: Long,
    ) : RecordedEvent {
        override val type: String get() = "touch_down"
    }

    data class Move(
        override val pointer: Int,
        override val x: Float,
        override val y: Float,
        override val time: Long,
    ) : RecordedEvent {
        override val type: String get() = "move"
    }

    data class TouchUp(
        override val pointer: Int,
        override val x: Float,
        override val y: Float,
        override val time: Long,
    ) : RecordedEvent {
        override val type: String get() = "touch_up"
    }
}

/** Sequência completa salva em disco. */
data class Recording(
    val name: String,
    val screen: ScreenSize,
    val events: List<RecordedEvent>,
)

/** Item da lista de gravações, sem carregar todos os eventos. */
data class RecordingSummary(
    val name: String,
    val fileName: String,
    val eventCount: Int,
    val updatedAt: Long,
)
