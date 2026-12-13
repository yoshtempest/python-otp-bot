package com.otpbot.mimic.accessibility

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.os.Build
import android.os.Handler
import android.view.InputDevice
import android.view.MotionEvent
import android.view.accessibility.AccessibilityEvent
import androidx.annotation.RequiresApi
import com.otpbot.mimic.MimicRuntime

/** Observa toques (Android 14+) e injeta gestos gravados. */
class MimicAccessibilityService : AccessibilityService() {

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
        setMotionEventCapture(false)
        MimicRuntime.onAccessibilityConnected()
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) = Unit

    override fun onInterrupt() = Unit

    override fun onMotionEvent(event: MotionEvent) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            MimicRuntime.onMotionEvent(event)
        }
    }

    override fun onDestroy() {
        MimicRuntime.onAccessibilityDisconnected()
        if (instance === this) instance = null
        super.onDestroy()
    }

    fun dispatchMimicGesture(
        gesture: GestureDescription,
        callback: GestureResultCallback,
    ): Boolean = dispatchGesture(gesture, callback, Handler(mainLooper))

    /**
     * Liga/desliga a observação de MotionEvents. Só fica ligada durante a
     * gravação para reduzir ao máximo qualquer interferência na entrada.
     */
    fun setMotionEventCapture(enabled: Boolean) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.UPSIDE_DOWN_CAKE) return
        configureMotionEventSources(enabled)
    }

    @RequiresApi(Build.VERSION_CODES.UPSIDE_DOWN_CAKE)
    private fun configureMotionEventSources(enabled: Boolean) {
        val info = serviceInfo
        runCatching {
            info.setMotionEventSources(
                if (enabled) InputDevice.SOURCE_TOUCHSCREEN else 0,
            )
            serviceInfo = info
        }
    }

    companion object {
        @Volatile
        var instance: MimicAccessibilityService? = null
            private set

        val isConnected: Boolean get() = instance != null
    }
}
