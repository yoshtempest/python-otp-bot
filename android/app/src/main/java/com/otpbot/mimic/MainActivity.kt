package com.otpbot.mimic

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import com.otpbot.mimic.ui.MimicScreen
import com.otpbot.mimic.ui.theme.MimicTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MimicTheme {
                MimicScreen()
            }
        }
    }
}
