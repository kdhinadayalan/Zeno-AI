package com.zenoai.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val NavyBg = Color(0xFF0B1220)
val NavySurface = Color(0xFF0F172A)
val NavySurfaceAlt = Color(0xFF1E293B)
val CyanAccent = Color(0xFF06B6D4)
val ElectricBlue = Color(0xFF2563EB)

private val DarkColorScheme = darkColorScheme(
    primary = CyanAccent,
    onPrimary = NavyBg,
    secondary = ElectricBlue,
    onSecondary = Color.White,
    background = NavyBg,
    onBackground = Color(0xFFF1F5F9),
    surface = NavySurface,
    onSurface = Color(0xFFF1F5F9),
    surfaceVariant = NavySurfaceAlt,
    onSurfaceVariant = Color(0xFF94A3B8),
    error = Color(0xFFF43F5E)
)

private val LightColorScheme = lightColorScheme(
    primary = ElectricBlue,
    onPrimary = Color.White,
    secondary = CyanAccent,
    onSecondary = Color.White,
    background = Color(0xFFF8FAFC),
    onBackground = Color(0xFF0F172A),
    surface = Color.White,
    onSurface = Color(0xFF0F172A),
    surfaceVariant = Color(0xFFE2E8F0),
    onSurfaceVariant = Color(0xFF475569),
    error = Color(0xFFE11D48)
)

@Composable
fun ZenoTheme(darkTheme: Boolean = true, content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColorScheme else LightColorScheme,
        content = content
    )
}
