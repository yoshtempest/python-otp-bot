package com.otpbot.mimic

import android.app.Application
import com.otpbot.mimic.shell.ShellAccess

class MimicApp : Application() {
    override fun onCreate() {
        super.onCreate()
        MimicRuntime.init(this)
        ShellAccess.init(this)
    }
}
