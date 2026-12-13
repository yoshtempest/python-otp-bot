package com.otpbot.mimic.shell

/** Roda no processo do Shizuku (shell/root) e executa comandos privilegiados. */
class ShellUserService : IShellService.Stub() {

    override fun run(command: String): String {
        return try {
            val process = ProcessBuilder("sh", "-c", command)
                .redirectErrorStream(true)
                .start()
            val output = process.inputStream.bufferedReader().use { it.readText() }
            process.waitFor()
            output
        } catch (exc: Exception) {
            "ERRO: ${exc.message}"
        }
    }

    override fun start(command: String, callback: IShellCallback): IShellProcess {
        val process = ProcessBuilder("sh", "-c", command)
            .redirectErrorStream(true)
            .start()

        Thread {
            try {
                process.inputStream.bufferedReader().useLines { lines ->
                    lines.forEach { line -> runCatching { callback.onLine(line) } }
                }
                runCatching { callback.onEnd(process.waitFor()) }
            } catch (exc: Exception) {
                runCatching { callback.onLine("ERRO: ${exc.message}") }
                runCatching { callback.onEnd(-1) }
            }
        }.apply {
            isDaemon = true
            start()
        }

        return object : IShellProcess.Stub() {
            override fun destroy() {
                process.destroy()
            }
        }
    }
}
