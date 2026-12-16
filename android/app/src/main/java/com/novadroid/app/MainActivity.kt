package com.novadroid.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AutoAwesome
import androidx.compose.material.icons.outlined.Bolt
import androidx.compose.material.icons.outlined.Checklist
import androidx.compose.material.icons.outlined.Dashboard
import androidx.compose.material.icons.outlined.Memory
import androidx.compose.material.icons.outlined.Psychology
import androidx.compose.material.icons.outlined.ScreenshotMonitor
import androidx.compose.material.icons.outlined.Settings
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationRail
import androidx.compose.material3.NavigationRailItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.ScrollableTabRow
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.novadroid.app.ui.automation.AutomationCenterScreen
import com.novadroid.app.ui.chat.HomeChatScreen
import com.novadroid.app.ui.memory.MemoryCenterScreen
import com.novadroid.app.ui.onboarding.OnboardingScreen
import com.novadroid.app.ui.screenintel.ScreenIntelligenceScreen
import com.novadroid.featuresettings.ModelManagerScreen
import com.novadroid.featuresettings.ProjectManagerScreen
import com.novadroid.featuresettings.SettingsPrivacyScreen
import com.novadroid.featuresettings.SystemActivityScreen
import com.novadroid.uicomponents.NovaDroidLogo
import com.novadroid.uicomponents.NovaDroidTheme
import dagger.hilt.android.AndroidEntryPoint

enum class NovaDestination(
    val label: String,
    val icon: ImageVector,
    val primaryGroup: Boolean
) {
    CHAT("Chat", Icons.Outlined.AutoAwesome, true),
    MEMORY("Memory", Icons.Outlined.Psychology, true),
    SCREEN("Screen", Icons.Outlined.ScreenshotMonitor, true),
    AUTOMATION("Automate", Icons.Outlined.Bolt, true),
    MODELS("Models", Icons.Outlined.Memory, false),
    PROJECTS("Projects", Icons.Outlined.Checklist, false),
    SETTINGS("Privacy", Icons.Outlined.Settings, false),
    ACTIVITY("Activity", Icons.Outlined.Dashboard, false)
}

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            val mainVm: MainViewModel = hiltViewModel()
            val prefs by mainVm.preferences.collectAsStateWithLifecycle()

            NovaDroidTheme(themeMode = prefs.themeMode) {
                if (!prefs.onboardingCompleted) {
                    Scaffold { padding ->
                        Box(Modifier.fillMaxSize().padding(padding)) {
                            OnboardingScreen(onFinish = mainVm::completeOnboarding)
                        }
                    }
                } else {
                    NovaDroidShell()
                }
            }
        }
    }
}

@Composable
private fun NovaDroidShell() {
    var current by rememberSaveable { mutableStateOf(NovaDestination.CHAT) }
    val hubDestinations = NovaDestination.entries.filter { !it.primaryGroup }

    BoxWithConstraints(modifier = Modifier.fillMaxSize()) {
        val isWide = maxWidth >= 680.dp

        if (isWide) {
            Scaffold { padding ->
                Row(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(padding)
                ) {
                    NavigationRail(
                        header = { NovaDroidLogo(size = 36.dp, modifier = Modifier.padding(top = 8.dp)) }
                    ) {
                        NovaDestination.entries.forEach { dest ->
                            NavigationRailItem(
                                selected = current == dest,
                                onClick = { current = dest },
                                icon = { Icon(dest.icon, contentDescription = dest.label) },
                                label = { Text(dest.label) }
                            )
                        }
                    }
                    Box(modifier = Modifier.weight(1f)) {
                        DestinationContent(
                            current = current,
                            onNavigate = { current = it }
                        )
                    }
                }
            }
        } else {
            Scaffold(
                bottomBar = {
                    NavigationBar {
                        NovaDestination.entries.filter { it.primaryGroup }.forEach { dest ->
                            NavigationBarItem(
                                selected = current == dest,
                                onClick = { current = dest },
                                icon = { Icon(dest.icon, contentDescription = dest.label) },
                                label = { Text(dest.label) }
                            )
                        }
                        val inHub = current in hubDestinations
                        NavigationBarItem(
                            selected = inHub,
                            onClick = {
                                if (!inHub) current = NovaDestination.MODELS
                            },
                            icon = { Icon(Icons.Outlined.Dashboard, contentDescription = "Suite") },
                            label = { Text("Suite") }
                        )
                    }
                }
            ) { padding ->
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(padding)
                ) {
                    if (current in hubDestinations) {
                        val selectedIdx = hubDestinations.indexOf(current).coerceAtLeast(0)
                        ScrollableTabRow(
                            selectedTabIndex = selectedIdx,
                            edgePadding = 12.dp,
                            containerColor = MaterialTheme.colorScheme.surface
                        ) {
                            hubDestinations.forEachIndexed { idx, dest ->
                                Tab(
                                    selected = idx == selectedIdx,
                                    onClick = { current = dest },
                                    text = { Text(dest.label) },
                                    icon = { Icon(dest.icon, contentDescription = null) }
                                )
                            }
                        }
                    }
                    Box(modifier = Modifier.weight(1f)) {
                        DestinationContent(
                            current = current,
                            onNavigate = { current = it }
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun DestinationContent(
    current: NovaDestination,
    onNavigate: (NovaDestination) -> Unit
) {
    when (current) {
        NovaDestination.CHAT -> HomeChatScreen(onOpenScreenIntel = { onNavigate(NovaDestination.SCREEN) })
        NovaDestination.MEMORY -> MemoryCenterScreen()
        NovaDestination.SCREEN -> ScreenIntelligenceScreen()
        NovaDestination.AUTOMATION -> AutomationCenterScreen()
        NovaDestination.MODELS -> ModelManagerScreen()
        NovaDestination.PROJECTS -> ProjectManagerScreen()
        NovaDestination.SETTINGS -> SettingsPrivacyScreen()
        NovaDestination.ACTIVITY -> SystemActivityScreen()
    }
}
