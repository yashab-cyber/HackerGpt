package com.novadroid.app.ui.onboarding

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AutoAwesome
import androidx.compose.material.icons.outlined.Lock
import androidx.compose.material.icons.outlined.Memory
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.novadroid.core.model.RoutingMode
import com.novadroid.uicomponents.GlassCard
import com.novadroid.uicomponents.NovaDroidLogo
import com.novadroid.uicomponents.StatusPill

@Composable
fun OnboardingScreen(
    onFinish: (RoutingMode) -> Unit
) {
    var step by remember { mutableIntStateOf(0) }
    var selectedMode by remember { mutableStateOf(RoutingMode.AUTO) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp),
        verticalArrangement = Arrangement.SpaceBetween
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                NovaDroidLogo(size = 40.dp)
                Text("NovaDroid", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            }
            StatusPill("STEP ${step + 1} / 3")
        }

        Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
            when (step) {
                0 -> {
                    Icon(
                        imageVector = Icons.Outlined.AutoAwesome,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.primary
                    )
                    Text(
                        text = "Your Context-Aware Android Operating Companion",
                        style = MaterialTheme.typography.headlineLarge
                    )
                    Text(
                        text = "NovaDroid combines hybrid local & cloud intelligence, semantic personal memory, explicit-consent screen OCR, voice conversations, and confirmation-gated Android automation.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                    GlassCard(highlighted = true) {
                        Text("Works Online & Offline", style = MaterialTheme.typography.titleMedium)
                        Spacer(Modifier.height(4.dp))
                        Text(
                            "Built-in NovaCore on-device memory RAG and local model support ensure helpfulness even with zero internet connectivity.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }

                1 -> {
                    Icon(
                        imageVector = Icons.Outlined.Lock,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.tertiary
                    )
                    Text(
                        text = "Transparent Privacy & User Consent",
                        style = MaterialTheme.typography.headlineLarge
                    )
                    GlassCard(highlighted = true) {
                        Text("Zero Covert Capture", style = MaterialTheme.typography.titleMedium)
                        Spacer(Modifier.height(6.dp))
                        Text(
                            "• Screen capture runs ONLY when you approve the Android MediaProjection dialog or trigger Accessibility inspection.\n" +
                                "• Password fields & financial/excluded apps are automatically protected.\n" +
                                "• API keys are encrypted with AES-256 Keystore.\n" +
                                "• Sensitive Android actions always require explicit confirmation.",
                            style = MaterialTheme.typography.bodyMedium
                        )
                    }
                }

                else -> {
                    Icon(
                        imageVector = Icons.Outlined.Memory,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.secondary
                    )
                    Text(
                        text = "Choose Your Default AI Routing Policy",
                        style = MaterialTheme.typography.headlineLarge
                    )
                    Text(
                        text = "You can switch models, configure cloud API keys, or toggle Offline Mode anytime in AI Model Manager.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                    GlassCard(highlighted = true) {
                        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            RoutingMode.entries.forEach { mode ->
                                val desc = when (mode) {
                                    RoutingMode.AUTO -> "Smart Hybrid: local for speed/privacy, cloud for complex reasoning"
                                    RoutingMode.LOCAL_ONLY -> "Strict On-Device: never sends queries to cloud providers"
                                    RoutingMode.CLOUD_PREFERRED -> "Cloud First: uses configured OpenAI / Anthropic / Gemini when online"
                                    RoutingMode.OFFLINE -> "Airplane Ready: strictly offline local processing"
                                }
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                                ) {
                                    FilterChip(
                                        selected = selectedMode == mode,
                                        onClick = { selectedMode = mode },
                                        label = { Text(mode.name.replace('_', ' ')) }
                                    )
                                    Text(
                                        text = desc,
                                        style = MaterialTheme.typography.labelMedium,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            if (step > 0) {
                OutlinedButton(onClick = { step -= 1 }) { Text("Back") }
            } else {
                Spacer(Modifier.height(1.dp))
            }

            if (step < 2) {
                Button(onClick = { step += 1 }) { Text("Continue") }
            } else {
                Button(onClick = { onFinish(selectedMode) }) { Text("Launch NovaDroid") }
            }
        }
    }
}
