package com.novadroid.app.ui.memory

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.novadroid.core.model.KnowledgeGraph
import com.novadroid.core.model.MemoryItem
import com.novadroid.core.model.MemoryLayer
import com.novadroid.core.model.MemorySearchHit
import com.novadroid.memory.KnowledgeGraphEngine
import com.novadroid.memory.MemoryRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import javax.inject.Inject

data class MemoryCenterUiState(
    val allMemories: List<MemoryItem> = emptyList(),
    val searchHits: List<MemorySearchHit> = emptyList(),
    val searchQuery: String = "",
    val graph: KnowledgeGraph = KnowledgeGraph(),
    val exportedText: String? = null
)

@HiltViewModel
class MemoryCenterViewModel @Inject constructor(
    private val repository: MemoryRepository,
    knowledgeGraphEngine: KnowledgeGraphEngine
) : ViewModel() {

    private val searchQuery = MutableStateFlow("")
    private val searchHits = MutableStateFlow<List<MemorySearchHit>>(emptyList())
    private val exportedText = MutableStateFlow<String?>(null)

    val uiState: StateFlow<MemoryCenterUiState> = combine(
        repository.memories,
        searchHits,
        searchQuery,
        knowledgeGraphEngine.graph,
        exportedText
    ) { memories, hits, query, graph, exportStr ->
        MemoryCenterUiState(
            allMemories = memories,
            searchHits = hits,
            searchQuery = query,
            graph = graph,
            exportedText = exportStr
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), MemoryCenterUiState())

    fun onSearchQueryChanged(query: String) {
        searchQuery.value = query
        viewModelScope.launch {
            searchHits.value = if (query.isBlank()) {
                emptyList()
            } else {
                repository.search(query, limit = 10)
            }
        }
    }

    fun createMemory(
        title: String,
        content: String,
        layer: MemoryLayer,
        category: String,
        tagsCsv: String,
        encrypt: Boolean
    ) {
        if (content.isBlank()) return
        val tags = tagsCsv.split(",").map { it.trim() }.filter { it.isNotEmpty() }
        viewModelScope.launch {
            repository.createMemory(
                title = title,
                content = content,
                layer = layer,
                category = category,
                sourceType = "manual",
                importance = if (layer == MemoryLayer.LONG_TERM) 0.8f else 0.5f,
                encryptSensitiveContent = encrypt,
                tags = tags
            )
        }
    }

    fun updateMemory(
        existing: MemoryItem,
        title: String,
        content: String,
        layer: MemoryLayer,
        tagsCsv: String
    ) {
        val tags = tagsCsv.split(",").map { it.trim() }.filter { it.isNotEmpty() }
        viewModelScope.launch {
            repository.updateMemory(
                id = existing.id,
                title = title,
                content = content,
                layer = layer,
                category = existing.category,
                importance = existing.importance,
                pinned = existing.pinned,
                tags = tags
            )
        }
    }

    fun togglePin(id: String) {
        viewModelScope.launch { repository.togglePin(id) }
    }

    fun deleteMemory(id: String) {
        viewModelScope.launch {
            repository.deleteMemory(id)
            if (searchQuery.value.isNotBlank()) {
                searchHits.value = repository.search(searchQuery.value, limit = 10)
            }
        }
    }

    fun exportMemories(asMarkdown: Boolean) {
        viewModelScope.launch {
            exportedText.value = if (asMarkdown) {
                repository.exportAsMarkdown()
            } else {
                repository.exportAsJson()
            }
        }
    }

    fun clearExportPreview() {
        exportedText.value = null
    }
}
