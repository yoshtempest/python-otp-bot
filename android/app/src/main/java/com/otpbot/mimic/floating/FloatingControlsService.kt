package com.otpbot.mimic.floating

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.Rect
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.os.IBinder
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import com.otpbot.mimic.MainActivity
import com.otpbot.mimic.MimicRuntime
import com.otpbot.mimic.MimicStatus
import com.otpbot.mimic.R
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.collect
import kotlinx.coroutines.launch

/** Painel flutuante para gravar/parar/reproduzir sem sair do jogo. */
class FloatingControlsService : Service() {
    private lateinit var windowManager: WindowManager
    private lateinit var params: WindowManager.LayoutParams
    private lateinit var statusView: TextView
    private lateinit var recordButton: Button
    private lateinit var stopButton: Button
    private lateinit var playButton: Button
    private var panel: LinearLayout? = null
    private var collectJob: Job? = null
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)

    override fun onCreate() {
        super.onCreate()
        createChannel()
        startForeground(NOTIFICATION_ID, buildNotification())
        _running.value = true

        if (!Settings.canDrawOverlays(this)) {
            Toast.makeText(this, "Conceda a permissão de sobreposição nas configurações.", Toast.LENGTH_LONG).show()
            stopSelf()
            return
        }

        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        addPanel()
        collectJob = scope.launch {
            MimicRuntime.status.collect { updateButtons(it) }
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int = START_NOT_STICKY

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        collectJob?.cancel()
        scope.cancel()
        panel?.let { view -> runCatching { windowManager.removeView(view) } }
        panel = null
        _panelBounds.value = null
        _running.value = false
        super.onDestroy()
    }

    private fun addPanel() {
        val container = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(8), dp(6), dp(8), dp(6))
            background = GradientDrawable().apply {
                cornerRadius = dp(20).toFloat()
                setColor(0xE6111827.toInt())
                setStroke(dp(1), 0xFF243044.toInt())
            }
        }

        val handle = TextView(this).apply {
            text = "≡"
            setTextColor(Color.WHITE)
            textSize = 20f
            setPadding(dp(8), dp(4), dp(10), dp(4))
            setOnTouchListener(dragListener())
        }

        statusView = TextView(this).apply {
            text = "Parado"
            setTextColor(0xFF94A3B8.toInt())
            textSize = 12f
            maxWidth = dp(150)
            setPadding(dp(4), 0, dp(8), 0)
        }

        recordButton = actionButton("●") {
            if (MimicRuntime.status.value is MimicStatus.Recording) {
                MimicRuntime.stopRecording()
            } else if (!MimicRuntime.startRecording(MimicRuntime.defaultRecordingName())) {
                toast("Ative acessibilidade (Android 14+) ou Shizuku/root para gravar.")
            }
            updateButtons(MimicRuntime.status.value)
        }
        stopButton = actionButton("■") {
            MimicRuntime.stopEverything()
            updateButtons(MimicRuntime.status.value)
        }
        playButton = actionButton("▶") {
            if (!MimicRuntime.playSelected()) {
                toast("Escolha uma gravação na tela principal.")
            }
            updateButtons(MimicRuntime.status.value)
        }

        container.addView(handle)
        container.addView(statusView)
        container.addView(recordButton)
        container.addView(stopButton)
        container.addView(playButton)

        params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            overlayWindowType(),
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT,
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = dp(16)
            y = dp(160)
        }

        windowManager.addView(container, params)
        panel = container
        container.post { updatePanelBounds(container) }
        updateButtons(MimicRuntime.status.value)
    }

    private fun actionButton(label: String, onClick: () -> Unit): Button =
        Button(this).apply {
            text = label
            textSize = 16f
            minWidth = dp(44)
            minHeight = dp(44)
            setPadding(dp(8), 0, dp(8), 0)
            setTextColor(Color.WHITE)
            backgroundTintList = ColorStateList.valueOf(0xFF1F2A3A.toInt())
            setOnClickListener { onClick() }
        }

    private fun updateButtons(status: MimicStatus) {
        if (!::recordButton.isInitialized) return
        val recording = status is MimicStatus.Recording
        val playing = status is MimicStatus.Playing
        recordButton.isEnabled = !playing
        recordButton.text = if (recording) "⏹" else "●"
        stopButton.isEnabled = recording || playing
        playButton.isEnabled = !recording
        statusView.text = when (status) {
            MimicStatus.Idle -> "Parado"
            is MimicStatus.Recording -> "Gravando"
            is MimicStatus.Playing -> "Reproduzindo"
        }
    }

    private fun dragListener(): View.OnTouchListener {
        var initialX = 0
        var initialY = 0
        var touchX = 0f
        var touchY = 0f
        return View.OnTouchListener { _, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    initialX = params.x
                    initialY = params.y
                    touchX = event.rawX
                    touchY = event.rawY
                    true
                }

                MotionEvent.ACTION_MOVE -> {
                    params.x = initialX + (event.rawX - touchX).toInt()
                    params.y = initialY + (event.rawY - touchY).toInt()
                    panel?.let {
                        windowManager.updateViewLayout(it, params)
                        updatePanelBounds(it)
                    }
                    true
                }

                else -> false
            }
        }
    }

    @Suppress("DEPRECATION")
    private fun overlayWindowType(): Int =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            WindowManager.LayoutParams.TYPE_PHONE
        }

    private fun createChannel() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val manager = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
        manager.createNotificationChannel(
            NotificationChannel(
                CHANNEL_ID,
                getString(R.string.floating_channel_name),
                NotificationManager.IMPORTANCE_LOW,
            ),
        )
    }

    @Suppress("DEPRECATION")
    private fun buildNotification(): Notification {
        val intent = Intent(this, MainActivity::class.java)
        val pending = PendingIntent.getActivity(
            this,
            0,
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, CHANNEL_ID)
        } else {
            Notification.Builder(this)
        }
        return builder
            .setContentTitle(getString(R.string.floating_notification_title))
            .setContentText(getString(R.string.floating_notification_text))
            .setSmallIcon(R.drawable.ic_launcher)
            .setContentIntent(pending)
            .setOngoing(true)
            .build()
    }

    private fun updatePanelBounds(view: View) {
        _panelBounds.value = Rect(
            params.x,
            params.y,
            params.x + view.width,
            params.y + view.height,
        )
    }

    private fun toast(message: String) {
        Toast.makeText(this, message, Toast.LENGTH_SHORT).show()
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    companion object {
        private const val CHANNEL_ID = "mimic_floating"
        private const val NOTIFICATION_ID = 42

        private val _running = MutableStateFlow(false)
        val running: StateFlow<Boolean> = _running.asStateFlow()

        private val _panelBounds = MutableStateFlow<Rect?>(null)
        val panelBounds: StateFlow<Rect?> = _panelBounds.asStateFlow()
    }
}
