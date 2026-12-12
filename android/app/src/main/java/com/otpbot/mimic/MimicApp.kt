package com.otpbot.mimic

import android.app.Application

class MimicApp : Application() {
    override fun onCreate() {
        super.onCreate()
        MimicRuntime.init(this)
    }
}
