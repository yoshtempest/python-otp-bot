package com.otpbot.mimic.floating

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.res.ColorStateList
import android.content.res.Configuration
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.Rect
import android.graphics.drawable.GradientDrawable
import android.graphics.drawable.Icon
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

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            MimicRuntime.stopEverything()
            stopSelf()
        }
        return START_NOT_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        panel?.let { view ->
            clampPosition(view)
            windowManager.updateViewLayout(view, params)
            updatePanelBounds(view)
        }
    }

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
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setPadding(dp(8), dp(6), dp(8), dp(6))
            background = GradientDrawable().apply {
                cornerRadius = dp(20).toFloat()
                setColor(0xE6111827.toInt())
                setStroke(dp(1), 0xFF243044.toInt())
            }
        }

        val drag = dragListener()

        val handle = TextView(this).apply {
            text = "≡"
            contentDescription = "Arraste para mover o painel"
            setTextColor(Color.WHITE)
            textSize = 18f
            setPadding(dp(8), dp(6), dp(8), dp(6))
            setOnTouchListener(drag)
        }

        statusView = TextView(this).apply {
            text = "●"
            setTextColor(0xFF94A3B8.toInt())
            textSize = 14f
            setPadding(dp(2), 0, dp(6), 0)
            setOnTouchListener(drag)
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
            x = prefs().getInt(KEY_X, dp(16))
            y = prefs().getInt(KEY_Y, dp(160))
        }

        windowManager.addView(container, params)
        panel = container
        container.setOnTouchListener(drag)
        container.post {
            clampPosition(container)
            windowManager.updateViewLayout(container, params)
            updatePanelBounds(container)
        }
        updateButtons(MimicRuntime.status.value)
    }

    private fun actionButton(label: String, onClick: () -> Unit): Button =
        Button(this).apply {
            text = label
            textSize = 14f
            minWidth = 0
            minHeight = 0
            setPadding(dp(4), 0, dp(4), 0)
            setTextColor(Color.WHITE)
            backgroundTintList = ColorStateList.valueOf(0xFF1F2A3A.toInt())
            layoutParams = LinearLayout.LayoutParams(dp(44), dp(44)).apply {
                topMargin = dp(4)
            }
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
        statusView.text = "●"
        statusView.setTextColor(
            when (status) {
                MimicStatus.Idle -> 0xFF94A3B8.toInt()
                is MimicStatus.Recording -> 0xFFFF6B7A.toInt()
                is MimicStatus.Playing -> 0xFF38E1A2.toInt()
            },
        )
        statusView.contentDescription = when (status) {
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
        return View.OnTouchListener { view, event ->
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
                    val target = panel ?: view
                    clampPosition(target)
                    windowManager.updateViewLayout(target, params)
                    updatePanelBounds(target)
                    true
                }

                MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                    savePosition()
                    true
                }

                else -> false
            }
        }
    }

    private fun clampPosition(view: View) {
        val metrics = resources.displayMetrics
        val maxX = (metrics.widthPixels - view.width).coerceAtLeast(0)
        val maxY = (metrics.heightPixels - view.height).coerceAtLeast(0)
        params.x = params.x.coerceIn(0, maxX)
        params.y = params.y.coerceIn(0, maxY)
    }

    private fun prefs() = getSharedPreferences(PREFS_NAME, MODE_PRIVATE)

    private fun savePosition() {
        prefs().edit()
            .putInt(KEY_X, params.x)
            .putInt(KEY_Y, params.y)
            .apply()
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
        val stopIntent = Intent(this, FloatingControlsService::class.java)
            .setAction(ACTION_STOP)
        val stopPending = PendingIntent.getService(
            this,
            1,
            stopIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        return builder
            .setContentTitle(getString(R.string.floating_notification_title))
            .setContentText(getString(R.string.floating_notification_text))
            .setSmallIcon(R.drawable.ic_launcher)
            .setContentIntent(pending)
            .setOngoing(true)
            .addAction(
                Notification.Action.Builder(
                    Icon.createWithResource(this, R.drawable.ic_launcher),
                    "Parar",
                    stopPending,
                ).build(),
            )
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
        private const val ACTION_STOP = "com.otpbot.mimic.action.STOP"
        private const val PREFS_NAME = "mimic_floating"
        private const val KEY_X = "panel_x"
        private const val KEY_Y = "panel_y"

        private val _running = MutableStateFlow(false)
        val running: StateFlow<Boolean> = _running.asStateFlow()

        private val _panelBounds = MutableStateFlow<Rect?>(null)
        val panelBounds: StateFlow<Rect?> = _panelBounds.asStateFlow()
    }
}
