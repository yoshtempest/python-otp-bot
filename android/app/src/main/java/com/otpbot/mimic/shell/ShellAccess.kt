package com.otpbot.mimic.shell

import android.content.ComponentName
import android.content.Context
import android.content.ServiceConnection
import android.content.pm.PackageManager
import android.os.IBinder
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import rikka.shizuku.Shizuku
import java.io.File

enum class ShellMode { NONE, SHIZUKU, ROOT }

data class ShellResult(val output: String, val exitCode: Int)

interface ShellHandle {
    fun destroy()
}

/**
 * Acesso a comandos de shell em Android antigo.
 *
 * Sem Android 14 não existe onMotionEvent. A alternativa é rodar `getevent` e
 * `input` com privilégio de shell (Shizuku) ou root.
 */
object ShellAccess {
    const val PERMISSION_REQUEST_CODE = 4242

    private val _mode = MutableStateFlow(ShellMode.NONE)
    val mode: StateFlow<ShellMode> = _mode.asStateFlow()

    private val _lastError = MutableStateFlow<String?>(null)
    val lastError: StateFlow<String?> = _lastError.asStateFlow()

    private lateinit var appContext: Context
    private var shellService: IShellService? = null
    private var binding = false

    @Volatile
    private var initialized = false

    private val serviceConnection = object : ServiceConnection {
        override fun onServiceConnected(name: ComponentName?, binder: IBinder?) {
            binding = false
            shellService = if (binder != null && binder.pingBinder()) {
                IShellService.Stub.asInterface(binder)
            } else {
                null
            }
            if (shellService != null) {
                _mode.value = ShellMode.SHIZUKU
                _lastError.value = null
            }
        }

        override fun onServiceDisconnected(name: ComponentName?) {
            binding = false
            shellService = null
            if (_mode.value == ShellMode.SHIZUKU) {
                _mode.value = if (hasRootBinary()) ShellMode.ROOT else ShellMode.NONE
            }
        }
    }

    fun init(context: Context) {
        if (initialized) return
        initialized = true
        appContext = context.applicationContext
        runCatching {
            Shizuku.addRequestPermissionResultListener(
                Shizuku.OnRequestPermissionResultListener { requestCode, grantResult ->
                    if (requestCode == PERMISSION_REQUEST_CODE) {
                        if (grantResult == PackageManager.PERMISSION_GRANTED) {
                            _lastError.value = null
                            refreshAsync()
                        } else {
                            _lastError.value = "Permissão do Shizuku negada."
                        }
                    }
                },
            )
        }
        refreshAsync()
    }

    fun refreshAsync() {
        Thread({ refresh() }, "shell-mode-check").start()
    }

    fun refresh() {
        if (shizukuReady()) bindShizukuService()
        _mode.value = when {
            shellService != null -> ShellMode.SHIZUKU
            hasRootBinary() -> ShellMode.ROOT
            else -> ShellMode.NONE
        }
    }

    fun shizukuAvailable(): Boolean =
        runCatching { Shizuku.pingBinder() }.getOrDefault(false)

    fun shizukuReady(): Boolean = runCatching {
        Shizuku.pingBinder() &&
            !Shizuku.isPreV11() &&
            Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED
    }.getOrDefault(false)

    fun requestShizukuPermission() {
        if (!shizukuAvailable()) {
            _lastError.value = "Shizuku não está rodando. Abra o Shizuku primeiro."
            return
        }
        runCatching { Shizuku.requestPermission(PERMISSION_REQUEST_CODE) }
            .onFailure { _lastError.value = it.message ?: it.toString() }
    }

    fun hasRootBinary(): Boolean = ROOT_BINARIES.any { File(it).exists() }

    fun testRoot(): Boolean {
        if (!hasRootBinary()) {
            _lastError.value = "Nenhum binário su encontrado neste aparelho."
            return false
        }
        val process = runCatching {
            ProcessBuilder("su", "-c", "id").redirectErrorStream(true).start()
        }.getOrNull()
        if (process == null) {
            _lastError.value = "Não foi possível executar su."
            return false
        }
        return try {
            val output = process.inputStream.bufferedReader().use { it.readText() }
            val finished = waitFor(process, 8000)
            if (!finished) process.destroy()
            if (finished && process.exitValue() == 0 && output.contains("uid=0")) {
                _mode.value = ShellMode.ROOT
                _lastError.value = null
                true
            } else {
                _lastError.value = "Root não autorizado."
                false
            }
        } catch (exc: Exception) {
            process.destroy()
            _lastError.value = exc.message ?: exc.toString()
            false
        }
    }

    fun testRootAsync() {
        Thread({ testRoot() }, "root-check").start()
    }

    fun run(command: String, timeoutMs: Long = 15000): ShellResult? {
        return when (_mode.value) {
            ShellMode.SHIZUKU -> {
                val service = shellService ?: return null
                runCatching { ShellResult(service.run(command), 0) }
                    .onFailure { _lastError.value = it.message ?: it.toString() }
                    .getOrNull()
            }

            ShellMode.ROOT -> runLocal(command, timeoutMs)

            ShellMode.NONE -> null
        }
    }

    fun startLines(
        command: String,
        onLine: (String) -> Unit,
        onEnd: (Int) -> Unit,
    ): ShellHandle? {
        return when (_mode.value) {
            ShellMode.SHIZUKU -> {
                val service = shellService ?: return null
                runCatching {
                    val callback = object : IShellCallback.Stub() {
                        override fun onLine(line: String) {
                            onLine(line)
                        }

                        override fun onEnd(exitCode: Int) {
                            onEnd(exitCode)
                        }
                    }
                    val process = service.start(command, callback)
                    object : ShellHandle {
                        override fun destroy() {
                            runCatching { process.destroy() }
                        }
                    }
                }.onFailure {
                    _lastError.value = it.message ?: it.toString()
                }.getOrNull()
            }

            ShellMode.ROOT -> {
                val process = runCatching {
                    ProcessBuilder("su", "-c", command)
                        .redirectErrorStream(true)
                        .start()
                }.getOrNull() ?: return null
                Thread {
                    try {
                        process.inputStream.bufferedReader().useLines { lines ->
                            lines.forEach(onLine)
                        }
                        onEnd(process.waitFor())
                    } catch (exc: Exception) {
                        onEnd(-1)
                    }
                }.apply {
                    isDaemon = true
                    start()
                }
                object : ShellHandle {
                    override fun destroy() {
                        process.destroy()
                    }
                }
            }

            ShellMode.NONE -> null
        }
    }

    private fun bindShizukuService() {
        if (binding || shellService != null) return
        if (runCatching { Shizuku.getVersion() < 10 }.getOrDefault(true)) {
            _lastError.value = "Atualize o Shizuku para usar este recurso."
            return
        }
        binding = true
        runCatching {
            Shizuku.bindUserService(userServiceArgs(), serviceConnection)
        }.onFailure {
            binding = false
            _lastError.value = it.message ?: it.toString()
        }
    }

    private fun userServiceArgs(): Shizuku.UserServiceArgs =
        Shizuku.UserServiceArgs(ComponentName(appContext, ShellUserService::class.java))
            .daemon(false)
            .processNameSuffix("shell")
            .debuggable(false)
            .version(1)

    private fun runLocal(command: String, timeoutMs: Long): ShellResult? {
        val process = runCatching {
            ProcessBuilder("su", "-c", command).redirectErrorStream(true).start()
        }.getOrNull() ?: return null
        return try {
            val output = process.inputStream.bufferedReader().use { it.readText() }
            if (!waitFor(process, timeoutMs)) {
                process.destroy()
                _lastError.value = "O comando demorou demais: $command"
                null
            } else {
                ShellResult(output, process.exitValue())
            }
        } catch (exc: Exception) {
            process.destroy()
            _lastError.value = exc.message ?: exc.toString()
            null
        }
    }

    private fun waitFor(process: Process, timeoutMs: Long): Boolean {
        val end = System.currentTimeMillis() + timeoutMs
        while (System.currentTimeMillis() < end) {
            try {
                process.exitValue()
                return true
            } catch (_: IllegalThreadStateException) {
                Thread.sleep(20)
            }
        }
        return false
    }

    private val ROOT_BINARIES = listOf(
        "/system/bin/su",
        "/system/xbin/su",
        "/sbin/su",
        "/su/bin/su",
    )
}
