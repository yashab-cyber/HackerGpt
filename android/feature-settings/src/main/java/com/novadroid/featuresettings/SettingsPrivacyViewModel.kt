package com.novadroid.featuresettings

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.novadroid.core.model.AppThemeMode
import com.novadroid.core.model.CloudProviderKind
import com.novadroid.core.model.PermissionStatusItem
import com.novadroid.core.model.VoiceConfig
import com.novadroid.database.LocalDataWiper
import com.novadroid.database.NovaPreferencesDataStore
import com.novadroid.database.NovaUserPreferences
import com.novadroid.networking.NovaBackendClient
import com.novadroid.security.PermissionAuditor
import com.novadroid.security.SecureCredentialStore
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import javax.inject.Inject

data class SettingsUiState(
    val prefs: NovaUserPreferences = NovaUserPreferences(),
    val maskedKeys: Map<CloudProviderKind, String> = emptyMap(),
    val maskedBackendToken: String = "Not configured",
    val permissions: List<PermissionStatusItem> = emptyList(),
    val backendHealthy: Boolean? = null,
    val wsConnected: Boolean = false,
    val statusMessage: String? = null
)

@HiltViewModel
class SettingsPrivacyViewModel @Inject constructor(
    private val preferencesDataStore: NovaPreferencesDataStore,
    private val credentialStore: SecureCredentialStore,
    private val permissionAuditor: PermissionAuditor,
    private val backendClient: NovaBackendClient,
    private val dataWiper: LocalDataWiper
) : ViewModel() {

    private val permissionsFlow = MutableStateFlow(permissionAuditor.inspectPermissions())
    private val backendHealthFlow = MutableStateFlow<Boolean?>(null)
    private val statusFlow = MutableStateFlow<String?>(null)

    init {
        credentialStore.refreshState()
    }

    val uiState: StateFlow<SettingsUiState> = combine(
        preferencesDataStore.preferences,
        credentialStore.configuredProviders,
        permissionsFlow,
        backendHealthFlow,
        backendClient.wsConnected,
        statusFlow
    ) { arr ->
        val prefs = arr[0] as NovaUserPreferences
        @Suppress("UNCHECKED_CAST")
        val perms = arr[2] as List<PermissionStatusItem>
        val healthy = arr[3] as Boolean?
        val ws = arr[4] as Boolean
        val msg = arr[5] as String?

        val masked = CloudProviderKind.entries
            .filter { it != CloudProviderKind.BACKEND_PROXY }
            .associateWith { credentialStore.maskKey(credentialStore.getApiKey(it)) }

        SettingsUiState(
            prefs = prefs,
            maskedKeys = masked,
            maskedBackendToken = credentialStore.maskKey(credentialStore.getBackendToken()),
            permissions = perms,
            backendHealthy = healthy,
            wsConnected = ws,
            statusMessage = msg
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), SettingsUiState())

    fun refreshPermissions() {
        permissionsFlow.value = permissionAuditor.inspectPermissions()
    }

    fun setThemeMode(mode: AppThemeMode) {
        viewModelScope.launch { preferencesDataStore.setThemeMode(mode) }
    }

    fun saveApiKey(provider: CloudProviderKind, key: String) {
        credentialStore.saveApiKey(provider, key)
        statusFlow.value = "Updated encrypted key for ${provider.name}"
    }

    fun saveBackendConfig(url: String, token: String, syncEnabled: Boolean) {
        viewModelScope.launch {
            preferencesDataStore.setBackendBaseUrl(url)
            preferencesDataStore.setBackendSyncEnabled(syncEnabled)
            if (token.isNotBlank()) credentialStore.saveBackendToken(token)
            val ok = backendClient.checkHealth(url)
            backendHealthFlow.value = ok
            if (ok && syncEnabled) {
                backendClient.connectWebSocket(url)
            } else if (!syncEnabled) {
                backendClient.disconnectWebSocket()
            }
            statusFlow.value = if (ok) "Connected to NovaDroid Backend" else "Saved config (backend unreachable)"
        }
    }

    fun setAllowCloudScreenUpload(allow: Boolean) {
        viewModelScope.launch { preferencesDataStore.setAllowCloudScreenUpload(allow) }
    }

    fun updateExcludedPackages(rawCsv: String) {
        val set = rawCsv.split(",").map { it.trim() }.filter { it.isNotEmpty() }.toSet()
        viewModelScope.launch {
            preferencesDataStore.setExcludedPackages(set)
            statusFlow.value = "Updated excluded apps list (${set.size} entries)"
        }
    }

    fun updateVoiceConfig(config: VoiceConfig) {
        viewModelScope.launch { preferencesDataStore.updateVoiceConfig(config) }
    }

    fun deleteAllLocalData() {
        viewModelScope.launch {
            backendClient.disconnectWebSocket()
            dataWiper.wipeAllLocalData()
            statusFlow.value = "All local memories, chats, keys, models, and logs permanently deleted."
        }
    }
}
