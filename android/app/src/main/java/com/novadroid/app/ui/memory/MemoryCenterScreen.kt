package com.novadroid.app.ui.memory

import android.content.Intent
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
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.Delete
import androidx.compose.material.icons.outlined.Edit
import androidx.compose.material.icons.outlined.Lock
import androidx.compose.material.icons.outlined.PushPin
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material.icons.outlined.Share
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.novadroid.core.model.KnowledgeNode
import com.novadroid.core.model.MemoryItem
import com.novadroid.core.model.MemoryLayer
import com.novadroid.uicomponents.GlassCard
import com.novadroid.uicomponents.KnowledgeGraphCanvas
import com.novadroid.uicomponents.StatusPill

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun MemoryCenterScreen(
    viewModel: MemoryCenterViewModel = hiltViewModel()
) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    val context = LocalContext.current

    var selectedTab by remember { mutableIntStateOf(0) }
    var showCreateDialog by remember { mutableStateOf(false) }
    var editingMemory by remember { mutableStateOf<MemoryItem?>(null) }
    var selectedGraphNode by remember { mutableStateOf<KnowledgeNode?>(null) }

    if (showCreateDialog || editingMemory != null) {
        MemoryEditorDialog(
            existing = editingMemory,
            onDismiss = {
                showCreateDialog = false
                editingMemory = null
            },
            onSave = { title, content, layer, tags, encrypt ->
                val target = editingMemory
                if (target == null) {
                    viewModel.createMemory(title, content, layer, "user_note", tags, encrypt)
                } else {
                    viewModel.updateMemory(target, title, content, layer, tags)
                }
                showCreateDialog = false
                editingMemory = null
            }
        )
    }

    state.exportedText?.let { exportPayload ->
        AlertDialog(
            onDismissRequest = viewModel::clearExportPreview,
            title = { Text("Memory Export Ready") },
            text = { Text(exportPayload.take(1200)) },
            confirmButton = {
                Button(onClick = {
                    val share = Intent(Intent.ACTION_SEND).apply {
                        type = "text/plain"
                        putExtra(Intent.EXTRA_TEXT, exportPayload)
                    }
                    context.startActivity(Intent.createChooser(share, "Export NovaDroid Memories"))
                    viewModel.clearExportPreview()
                }) {
                    Icon(Icons.Outlined.Share, contentDescription = null)
                    Spacer(Modifier.padding(4.dp))
                    Text("Share / Save")
                }
            },
            dismissButton = {
                OutlinedButton(onClick = viewModel::clearExportPreview) { Text("Close") }
            }
        )
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(16.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column {
                Text("Memory Center", style = MaterialTheme.typography.headlineLarge)
                Text(
                    text = "${state.allMemories.size} memories • ${state.graph.nodes.size} graph entities",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
            Button(onClick = { showCreateDialog = true }) {
                Icon(Icons.Outlined.Add, contentDescription = null)
                Spacer(Modifier.padding(2.dp))
                Text("Add")
            }
        }

        Spacer(Modifier.height(10.dp))

        OutlinedTextField(
            value = state.searchQuery,
            onValueChange = viewModel::onSearchQueryChanged,
            leadingIcon = { Icon(Icons.Outlined.Search, contentDescription = null) },
            placeholder = { Text("Semantic search across memories & graph...") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth()
        )

        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(onClick = { viewModel.exportMemories(asMarkdown = true) }) {
                Text("Export Markdown")
            }
            OutlinedButton(onClick = { viewModel.exportMemories(asMarkdown = false) }) {
                Text("Export JSON")
            }
        }

        Spacer(Modifier.height(10.dp))
        val tabs = listOf("All", "Long-Term", "Short-Term", "Graph")
        TabRow(selectedTabIndex = selectedTab) {
            tabs.forEachIndexed { idx, title ->
                Tab(
                    selected = selectedTab == idx,
                    onClick = { selectedTab = idx },
                    text = { Text(title) }
                )
            }
        }

        Spacer(Modifier.height(10.dp))

        if (selectedTab == 3) {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                item {
                    GlassCard(highlighted = true) {
                        Text("Personal Knowledge Graph", style = MaterialTheme.typography.titleMedium)
                        Text(
                            text = "Tap any node to inspect people, projects, and linked topics",
                            style = MaterialTheme.typography.labelMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                        Spacer(Modifier.height(8.dp))
                        KnowledgeGraphCanvas(
                            graph = state.graph,
                            selectedNodeId = selectedGraphNode?.id,
                            onSelectNode = { selectedGraphNode = it }
                        )
                    }
                }
                selectedGraphNode?.let { node ->
                    item {
                        val nodeById = state.graph.nodes.associateBy { it.id }
                        val connections = state.graph.edges.filter {
                            it.sourceNodeId == node.id || it.targetNodeId == node.id
                        }.mapNotNull { edge ->
                            val other = if (edge.sourceNodeId == node.id) nodeById[edge.targetNodeId] else nodeById[edge.sourceNodeId]
                            other?.let { "${edge.relation} -> ${it.label} (${it.nodeType})" }
                        }
                        GlassCard {
                            Text("${node.label} (${node.nodeType})", style = MaterialTheme.typography.titleMedium)
                            Spacer(Modifier.height(4.dp))
                            if (connections.isEmpty()) {
                                Text("No outgoing relations yet.", style = MaterialTheme.typography.bodyMedium)
                            } else {
                                connections.forEach { Text("• $it", style = MaterialTheme.typography.bodyMedium) }
                            }
                        }
                    }
                }
            }
        } else {
            val displayedMemories = if (state.searchQuery.isNotBlank()) {
                state.searchHits.map { it.memory to it.score }
            } else {
                state.allMemories.filter {
                    when (selectedTab) {
                        1 -> it.layer == MemoryLayer.LONG_TERM
                        2 -> it.layer == MemoryLayer.SHORT_TERM
                        else -> true
                    }
                }.map { it to null }
            }

            LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                if (displayedMemories.isEmpty()) {
                    item {
                        GlassCard {
                            Text(
                                text = "No memories in this view yet. Add a note or analyze your screen to save knowledge.",
                                style = MaterialTheme.typography.bodyMedium,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }
                }
                items(displayedMemories, key = { it.first.id }) { (mem, score) ->
                    GlassCard(highlighted = mem.pinned) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(Modifier.weight(1f)) {
                                Text(mem.title, style = MaterialTheme.typography.titleMedium)
                                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                    StatusPill(mem.layer.name.replace('_', ' '))
                                    if (score != null) {
                                        StatusPill("${(score * 100).toInt()}% match", MaterialTheme.colorScheme.tertiary)
                                    }
                                    if (mem.encrypted) {
                                        Icon(Icons.Outlined.Lock, contentDescription = "Encrypted", tint = MaterialTheme.colorScheme.tertiary)
                                    }
                                }
                            }
                            Row {
                                IconButton(onClick = { viewModel.togglePin(mem.id) }) {
                                    Icon(
                                        Icons.Outlined.PushPin,
                                        contentDescription = "Pin",
                                        tint = if (mem.pinned) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant
                                    )
                                }
                                IconButton(onClick = { editingMemory = mem }) {
                                    Icon(Icons.Outlined.Edit, contentDescription = "Edit")
                                }
                                IconButton(onClick = { viewModel.deleteMemory(mem.id) }) {
                                    Icon(Icons.Outlined.Delete, contentDescription = "Delete")
                                }
                            }
                        }
                        Spacer(Modifier.height(6.dp))
                        Text(mem.content, style = MaterialTheme.typography.bodyMedium)
                        if (mem.tags.isNotEmpty()) {
                            Spacer(Modifier.height(6.dp))
                            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                mem.tags.forEach { tag -> StatusPill("#$tag", MaterialTheme.colorScheme.secondary) }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun MemoryEditorDialog(
    existing: MemoryItem?,
    onDismiss: () -> Unit,
    onSave: (title: String, content: String, layer: MemoryLayer, tags: String, encrypt: Boolean) -> Unit
) {
    var title by remember { mutableStateOf(existing?.title.orEmpty()) }
    var content by remember { mutableStateOf(existing?.content.orEmpty()) }
    var layer by remember { mutableStateOf(existing?.layer ?: MemoryLayer.LONG_TERM) }
    var tags by remember { mutableStateOf(existing?.tags?.joinToString(", ").orEmpty()) }
    var encrypt by remember { mutableStateOf(existing?.encrypted ?: false) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(if (existing == null) "Save New Memory" else "Edit Memory") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = title,
                    onValueChange = { title = it },
                    label = { Text("Title") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                OutlinedTextField(
                    value = content,
                    onValueChange = { content = it },
                    label = { Text("Content") },
                    minLines = 3,
                    modifier = Modifier.fillMaxWidth()
                )
                OutlinedTextField(
                    value = tags,
                    onValueChange = { tags = it },
                    label = { Text("Tags (comma-separated)") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    MemoryLayer.entries.forEach { l ->
                        FilterChip(
                            selected = layer == l,
                            onClick = { layer = l },
                            label = { Text(l.name.replace('_', ' ')) }
                        )
                    }
                }
                if (existing == null) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Encrypt with Keystore AES-256")
                        Switch(checked = encrypt, onCheckedChange = { encrypt = it })
                    }
                }
            }
        },
        confirmButton = {
            Button(
                onClick = { onSave(title, content, layer, tags, encrypt) },
                enabled = content.isNotBlank()
            ) {
                Text("Save")
            }
        },
        dismissButton = {
            OutlinedButton(onClick = onDismiss) { Text("Cancel") }
        }
    )
}
