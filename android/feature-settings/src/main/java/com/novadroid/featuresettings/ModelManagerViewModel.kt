package com.novadroid.featuresettings

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.novadroid.core.model.AiModelSpec
import com.novadroid.core.model.CloudProviderKind
import com.novadroid.core.model.RouteTarget
import com.novadroid.core.model.RoutingMode
import com.novadroid.database.NovaPreferencesDataStore
import com.novadroid.database.NovaUserPreferences
import com.novadroid.database.UsageMetricDao
import com.novadroid.localmodels.LocalModelRegistry
import com.novadroid.localmodels.ModelDownloadManager
import com.novadroid.localmodels.ModelDownloadProgress
import com.novadroid.networking.ConnectivityMonitor
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import javax.inject.Inject

data class UsageOverview(
    val totalRequests: Int = 0,
    val localRequests: Int = 0,
    val cloudRequests: Int = 0,
    val offlineFallbacks: Int = 0,
    val totalTokens: Int = 0,
    val avgLatencyMs: Long = 0L
)

data class ModelManagerUiState(
    val prefs: NovaUserPreferences = NovaUserPreferences(),
    val models: List<AiModelSpec> = emptyList(),
    val downloads: Map<String, ModelDownloadProgress> = emptyMap(),
    val usage: UsageOverview = UsageOverview(),
    val isOnline: Boolean = true
)

@HiltViewModel
class ModelManagerViewModel @Inject constructor(
    private val registry: LocalModelRegistry,
    private val downloadManager: ModelDownloadManager,
    private val preferencesDataStore: NovaPreferencesDataStore,
    private val usageMetricDao: UsageMetricDao,
    connectivityMonitor: ConnectivityMonitor
) : ViewModel() {

    init {
        viewModelScope.launch { registry.ensureSeeded() }
    }

    val uiState: StateFlow<ModelManagerUiState> = combine(
        preferencesDataStore.preferences,
        registry.models,
        downloadManager.downloads,
        usageMetricDao.observeMetrics(),
        connectivityMonitor.isOnline
    ) { prefs, models, downloads, metrics, online ->
        val total = metrics.size
        val localCount = metrics.count { it.routeTarget == RouteTarget.LOCAL.name }
        val cloudCount = metrics.count { it.routeTarget == RouteTarget.CLOUD.name }
        val fallbacks = metrics.count { it.offlineFallback }
        val tokens = metrics.sumOf { it.promptTokens + it.completionTokens }
        val avgLat = if (total == 0) 0L else metrics.sumOf { it.latencyMs } / total

        ModelManagerUiState(
            prefs = prefs,
            models = models,
            downloads = downloads,
            usage = UsageOverview(total, localCount, cloudCount, fallbacks, tokens, avgLat),
            isOnline = online
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), ModelManagerUiState())

    fun setRoutingMode(mode: RoutingMode) {
        viewModelScope.launch { preferencesDataStore.setRoutingMode(mode) }
    }

    fun setOfflineMode(offline: Boolean) {
        viewModelScope.launch { preferencesDataStore.setOfflineMode(offline) }
    }

    fun setCloudProvider(provider: CloudProviderKind) {
        viewModelScope.launch { preferencesDataStore.setCloudProvider(provider) }
    }

    fun setLocalEndpointUrl(url: String) {
        viewModelScope.launch { preferencesDataStore.setLocalEndpointUrl(url) }
    }

    fun activateModel(modelId: String) {
        viewModelScope.launch { registry.switchActiveModel(modelId) }
    }

    fun downloadModel(model: AiModelSpec) {
        downloadManager.startDownload(model)
    }

    fun cancelDownload(modelId: String) {
        downloadManager.cancelDownload(modelId)
    }

    fun deleteDownloadedModel(modelId: String) {
        viewModelScope.launch { registry.removeDownloadedModel(modelId) }
    }
}
