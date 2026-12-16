package com.novadroid.uicomponents

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import com.novadroid.core.model.AppThemeMode

object NovaColors {
    val ObsidianBg = Color(0xFF070B14)
    val ObsidianSurface = Color(0xFF0F1626)
    val ObsidianSurfaceHigh = Color(0xFF172138)
    val ObsidianOutline = Color(0xFF283655)
    val CyanNeural = Color(0xFF38BDF8)
    val VioletPulse = Color(0xFF818CF8)
    val EmeraldSafe = Color(0xFF34D399)
    val AmberWarn = Color(0xFFFBBF24)
    val CrimsonAlert = Color(0xFFF87171)

    val QuartzBg = Color(0xFFF5F7FB)
    val QuartzSurface = Color(0xFFFFFFFF)
    val QuartzSurfaceHigh = Color(0xFFEAF0FA)
    val QuartzOutline = Color(0xFFD0DCF0)
    val CobaltPrimary = Color(0xFF0284C7)
    val IndigoSecondary = Color(0xFF4F46E5)
    val TealTertiary = Color(0xFF059669)
}

private val ObsidianDarkColorScheme = darkColorScheme(
    primary = NovaColors.CyanNeural,
    onPrimary = Color(0xFF031926),
    primaryContainer = Color(0xFF0E344D),
    onPrimaryContainer = Color(0xFFBAE6FD),
    secondary = NovaColors.VioletPulse,
    onSecondary = Color(0xFF121238),
    secondaryContainer = Color(0xFF262B5C),
    onSecondaryContainer = Color(0xFFE0E7FF),
    tertiary = NovaColors.EmeraldSafe,
    onTertiary = Color(0xFF032318),
    background = NovaColors.ObsidianBg,
    onBackground = Color(0xFFF1F5F9),
    surface = NovaColors.ObsidianSurface,
    onSurface = Color(0xFFE2E8F0),
    surfaceVariant = NovaColors.ObsidianSurfaceHigh,
    onSurfaceVariant = Color(0xFF94A3B8),
    outline = NovaColors.ObsidianOutline,
    error = NovaColors.CrimsonAlert
)

private val LuminousLightColorScheme = lightColorScheme(
    primary = NovaColors.CobaltPrimary,
    onPrimary = Color.White,
    primaryContainer = Color(0xFFE0F2FE),
    onPrimaryContainer = Color(0xFF0C4A6E),
    secondary = NovaColors.IndigoSecondary,
    onSecondary = Color.White,
    secondaryContainer = Color(0xFFE0E7FF),
    onSecondaryContainer = Color(0xFF1E1B4B),
    tertiary = NovaColors.TealTertiary,
    onTertiary = Color.White,
    background = NovaColors.QuartzBg,
    onBackground = Color(0xFF0F172A),
    surface = NovaColors.QuartzSurface,
    onSurface = Color(0xFF0F172A),
    surfaceVariant = NovaColors.QuartzSurfaceHigh,
    onSurfaceVariant = Color(0xFF475569),
    outline = NovaColors.QuartzOutline,
    error = Color(0xFFDC2626)
)

private val NovaTypography = Typography(
    headlineLarge = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Bold,
        fontSize = 26.sp,
        lineHeight = 32.sp,
        letterSpacing = (-0.5).sp
    ),
    headlineSmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.SemiBold,
        fontSize = 20.sp,
        lineHeight = 26.sp
    ),
    titleMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.SemiBold,
        fontSize = 16.sp,
        lineHeight = 22.sp
    ),
    bodyMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Normal,
        fontSize = 14.sp,
        lineHeight = 20.sp
    ),
    labelMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Medium,
        fontSize = 12.sp,
        lineHeight = 16.sp,
        letterSpacing = 0.3.sp
    )
)

@Composable
fun NovaDroidTheme(
    themeMode: AppThemeMode = AppThemeMode.DARK,
    content: @Composable () -> Unit
) {
    val useDark = when (themeMode) {
        AppThemeMode.DARK -> true
        AppThemeMode.LIGHT -> false
        AppThemeMode.SYSTEM -> isSystemInDarkTheme()
    }
    val colors = if (useDark) ObsidianDarkColorScheme else LuminousLightColorScheme

    MaterialTheme(
        colorScheme = colors,
        typography = NovaTypography,
        content = content
    )
}
