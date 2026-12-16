package com.novadroid.app.ui.screenintel

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.graphics.ImageDecoder
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.provider.MediaStore
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AccessibilityNew
import androidx.compose.material.icons.outlined.BookmarkAdd
import androidx.compose.material.icons.outlined.Image
import androidx.compose.material.icons.outlined.ScreenshotMonitor
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.Icon
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.novadroid.screenintel.ScreenCaptureService
import com.novadroid.uicomponents.ActionConfirmationDialog
import com.novadroid.uicomponents.GlassCard
import com.novadroid.uicomponents.StatusPill

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ScreenIntelligenceScreen(
    viewModel: ScreenIntelligenceViewModel = hiltViewModel()
) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    val context = LocalContext.current

    var manualText by remember { mutableStateOf("") }
    var manualAppLabel by remember { mutableStateOf("Article / Message") }
    var memoryTitleInput by remember { mutableStateOf("") }
    val selectedImportant = remember(state.latestCapture?.id) {
        mutableStateListOf<String>().apply {
            state.latestCapture?.importantItems?.let { addAll(it) }
        }
    }

    val projectionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (result.resultCode == Activity.RESULT_OK && result.data != null) {
            val svcIntent = Intent(context, ScreenCaptureService::class.java).apply {
                putExtra(ScreenCaptureService.EXTRA_RESULT_CODE, result.resultCode)
                putExtra(ScreenCaptureService.EXTRA_RESULT_DATA, result.data)
            }
            ContextCompat.startForegroundService(context, svcIntent)
        }
    }

    val imagePickerLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.GetContent()
    ) { uri ->
        if (uri != null) {
            runCatching {
                val bmp = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                    ImageDecoder.decodeBitmap(ImageDecoder.createSource(context.contentResolver, uri))
                } else {
                    @Suppress("DEPRECATION")
                    MediaStore.Images.Media.getBitmap(context.contentResolver, uri)
                }
                viewModel.analyzeBitmap(bmp, appLabel = "Imported Screenshot")
            }
        }
    }

    state.pendingConfirmation?.let { act ->
        ActionConfirmationDialog(
            action = act,
            onConfirm = viewModel::confirmAction,
            onDismiss = viewModel::dismissAction
        )
    }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        item {
            Text("Screen Intelligence", style = MaterialTheme.typography.headlineLarge)
            Text(
                text = "Consent-gated OCR, UI context inspection & selective memory capture",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }

        if (state.isAnalyzing) {
            item { LinearProgressIndicator(modifier = Modifier.fillMaxWidth()) }
        }

        state.statusMessage?.let { msg ->
            item {
                GlassCard(highlighted = true) {
                    Text(msg, style = MaterialTheme.typography.bodyMedium)
                }
            }
        }

        // Consent & Capture triggers
        item {
            GlassCard(highlighted = true) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("On-Demand Screen Capture", style = MaterialTheme.typography.titleMedium)
                    StatusPill("EXPLICIT CONSENT", MaterialTheme.colorScheme.tertiary)
                }
                Spacer(Modifier.height(6.dp))
                Text(
                    text = "NovaDroid never captures your screen secretly. Each capture requires your explicit tap and OS authorization.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Spacer(Modifier.height(10.dp))
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Button(onClick = {
                        val mgr = context.getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
                        projectionLauncher.launch(mgr.createScreenCaptureIntent())
                    }) {
                        Icon(Icons.Outlined.ScreenshotMonitor, contentDescription = null)
                        Spacer(Modifier.padding(4.dp))
                        Text("Capture Screen")
                    }
                    OutlinedButton(onClick = { imagePickerLauncher.launch("image/*") }) {
                        Icon(Icons.Outlined.Image, contentDescription = null)
                        Spacer(Modifier.padding(4.dp))
                        Text("OCR Image")
                    }
                }
            }
        }

        // Accessibility UI tree reader
        item {
            GlassCard {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(Modifier.weight(1f)) {
                        Text("Accessibility UI Context Reader", style = MaterialTheme.typography.titleMedium)
                        Text(
                            text = if (state.accessibilityRunning) "Service connected (password fields ignored)" else "Enable in Android Accessibility Settings",
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                    Switch(
                        checked = state.inspectionArmed,
                        onCheckedChange = viewModel::toggleInspectionArmed
                    )
                }
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (!state.accessibilityRunning) {
                        OutlinedButton(onClick = {
                            context.startActivity(
                                Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                            )
                        }) {
                            Icon(Icons.Outlined.AccessibilityNew, contentDescription = null)
                            Spacer(Modifier.padding(4.dp))
                            Text("Enable Service")
                        }
                    }
                    Button(
                        onClick = viewModel::inspectCurrentAccessibilitySnapshot,
                        enabled = state.uiSnapshot.elements.isNotEmpty()
                    ) {
                        Text("Analyze Buffered UI (${state.uiSnapshot.elements.size})")
                    }
                }
            }
        }

        // Manual screen/article/document text analyzer
        item {
            GlassCard {
                Text("Analyze Text, Article, Message, or Webpage", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(
                    value = manualAppLabel,
                    onValueChange = { manualAppLabel = it },
                    label = { Text("Source Label (e.g., Chrome, Email, PDF)") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(
                    value = manualText,
                    onValueChange = { manualText = it },
                    label = { Text("Paste screen text or article to summarize & extract entities") },
                    minLines = 3,
                    modifier = Modifier.fillMaxWidth()
                )
                Spacer(Modifier.height(8.dp))
                Button(
                    onClick = {
                        viewModel.analyzePastedOrUiContent("manual.text", manualAppLabel, manualText)
                    },
                    enabled = manualText.isNotBlank()
                ) {
                    Text("Summarize & Extract Info")
                }
            }
        }

        // Latest Result
        state.latestCapture?.let { cap ->
            item {
                GlassCard(highlighted = true) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Analysis Result", style = MaterialTheme.typography.titleMedium)
                        StatusPill(cap.screenType.uppercase())
                    }
                    Spacer(Modifier.height(6.dp))
                    Text(cap.summary, style = MaterialTheme.typography.bodyMedium)

                    if (cap.importantItems.isNotEmpty()) {
                        Spacer(Modifier.height(10.dp))
                        Text("Important Information (select to save):", style = MaterialTheme.typography.labelMedium)
                        cap.importantItems.forEach { item ->
                            val checked = item in selectedImportant
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Checkbox(
                                    checked = checked,
                                    onCheckedChange = {
                                        if (checked) selectedImportant.remove(item) else selectedImportant.add(item)
                                    }
                                )
                                Text(item, style = MaterialTheme.typography.bodyMedium)
                            }
                        }
                    }

                    Spacer(Modifier.height(8.dp))
                    OutlinedTextField(
                        value = memoryTitleInput,
                        onValueChange = { memoryTitleInput = it },
                        label = { Text("Optional Memory Title") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth()
                    )
                    Spacer(Modifier.height(8.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(
                            onClick = {
                                viewModel.saveSelectedToMemory(cap, selectedImportant.toList(), memoryTitleInput)
                                memoryTitleInput = ""
                            }
                        ) {
                            Icon(Icons.Outlined.BookmarkAdd, contentDescription = null)
                            Spacer(Modifier.padding(4.dp))
                            Text(if (cap.savedMemoryId != null) "Saved to Memory" else "Save to Memory")
                        }
                    }

                    if (cap.suggestedActions.isNotEmpty()) {
                        Spacer(Modifier.height(10.dp))
                        Text("Suggested Actions:", style = MaterialTheme.typography.labelMedium)
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            cap.suggestedActions.forEach { act ->
                                OutlinedButton(onClick = { viewModel.requestAction(act) }) {
                                    Text(act.label)
                                }
                            }
                        }
                    }
                }
            }
        }

        if (state.history.isNotEmpty()) {
            item { Text("Previously Analyzed Screens", style = MaterialTheme.typography.titleMedium) }
            items(state.history.take(10), key = { it.id }) { hist ->
                GlassCard {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(Modifier.weight(1f)) {
                            Text("${hist.appLabel} (${hist.screenType})", style = MaterialTheme.typography.titleMedium)
                            Text(
                                text = hist.summary.take(140),
                                style = MaterialTheme.typography.bodyMedium,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                        OutlinedButton(onClick = { viewModel.selectHistoryItem(hist) }) {
                            Text("Recall")
                        }
                    }
                }
            }
        }
    }
}
