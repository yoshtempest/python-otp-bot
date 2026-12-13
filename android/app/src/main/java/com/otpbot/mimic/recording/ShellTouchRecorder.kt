package com.otpbot.mimic.recording

import com.otpbot.mimic.shell.ShellAccess
import com.otpbot.mimic.shell.ShellHandle

/**
 * Grava toques em Android antigo lendo `getevent` por Shizuku ou root.
 *
 * O Android só entrega MotionEvents à acessibilidade a partir do 14; abaixo
 * disso o shell privilegiado é a única forma prática de observar o touchscreen.
 */
class ShellTouchRecorder(
    private val onEvent: (RecordedEvent) -> Unit,
    private val onLog: (String) -> Unit = {},
) {
    @Volatile
    private var handle: ShellHandle? = null

    @Volatile
    private var stopping = false

    @Volatile
    private var parser: GetEventParser? = null

    var screen: ScreenSize = ScreenSize(0, 0)
        private set

    val active: Boolean get() = handle != null

    @Synchronized
    fun start() {
        if (active) return
        val listing = ShellAccess.run("getevent -lp")?.output
            ?: throw IllegalStateException("Sem acesso ao shell. Ative o Shizuku ou o root.")
        val device = GetEventParser.parseTouchDevice(listing)
            ?: throw IllegalStateException("Nenhum touchscreen encontrado pelo getevent.")
        val sizeText = ShellAccess.run("wm size")?.output
            ?: throw IllegalStateException("Não consegui ler o tamanho da tela.")

        screen = GetEventParser.parseScreenSize(sizeText)
        stopping = false
        val eventParser = GetEventParser(device, screen, onEvent)
        parser = eventParser

        val started = ShellAccess.startLines(
            "getevent -t ${device.path} 2>&1",
            onLine = { line ->
                if (!stopping) eventParser.feed(line)
            },
            onEnd = { code ->
                eventParser.finish()
                if (!stopping) onLog("getevent encerrou (código $code).")
            },
        ) ?: throw IllegalStateException("Não consegui iniciar o getevent.")

        handle = started
        onLog(
            "Gravando via ${ShellAccess.mode.value.name.lowercase()} em " +
                "${device.path} (${device.name.ifBlank { "touchscreen" }}).",
        )
    }

    @Synchronized
    fun stop() {
        stopping = true
        handle?.destroy()
        handle = null
        parser?.finish()
        parser = null
    }
}
