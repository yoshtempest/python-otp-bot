package com.otpbot.mimic.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val MimicColors = darkColorScheme(
    primary = Color(0xFF38E1A2),
    onPrimary = Color(0xFF002114),
    primaryContainer = Color(0xFF0B3D2C),
    onPrimaryContainer = Color(0xFFB6F5DD),
    secondary = Color(0xFF60A5FA),
    background = Color(0xFF080B12),
    onBackground = Color(0xFFE5EDF7),
    surface = Color(0xFF111827),
    onSurface = Color(0xFFE5EDF7),
    surfaceVariant = Color(0xFF1F2A3A),
    onSurfaceVariant = Color(0xFF94A3B8),
    outline = Color(0xFF243044),
    error = Color(0xFFFF6B7A),
)

@Composable
fun MimicTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = MimicColors,
        typography = Typography(),
        content = content,
    )
}
