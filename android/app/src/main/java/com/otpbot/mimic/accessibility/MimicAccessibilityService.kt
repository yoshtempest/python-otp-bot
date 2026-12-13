package com.otpbot.mimic.accessibility

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.AccessibilityServiceInfo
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
        enableMotionEventCapture()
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
     * O Android 14 exige declarar as fontes de MotionEvent no
     * AccessibilityServiceInfo antes de receber os eventos.
     */
    private fun enableMotionEventCapture() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            configureMotionEventSources()
        }
    }

    @RequiresApi(Build.VERSION_CODES.UPSIDE_DOWN_CAKE)
    private fun configureMotionEventSources() {
        val info = serviceInfo
        runCatching {
            info.flags = info.flags or AccessibilityServiceInfo.FLAG_SEND_MOTION_EVENTS
            info.setMotionEventSources(InputDevice.SOURCE_TOUCHSCREEN)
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
