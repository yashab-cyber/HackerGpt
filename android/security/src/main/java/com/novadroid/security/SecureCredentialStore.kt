package com.novadroid.security

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import com.novadroid.core.model.CloudProviderKind
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class SecureCredentialStore @Inject constructor(
    @ApplicationContext private val context: Context
) {
    private val prefs: SharedPreferences by lazy {
        val masterKey = MasterKey.Builder(context)
            .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
            .build()
        EncryptedSharedPreferences.create(
            context,
            "novadroid_secure_credentials",
            masterKey,
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
        )
    }

    private val _configuredProviders = MutableStateFlow<Set<CloudProviderKind>>(emptySet())
    val configuredProviders: StateFlow<Set<CloudProviderKind>> = _configuredProviders.asStateFlow()

    fun refreshState() {
        val set = CloudProviderKind.entries.filter { getApiKey(it).isNotBlank() }.toSet()
        _configuredProviders.value = set
    }

    fun saveApiKey(provider: CloudProviderKind, apiKey: String) {
        val trimmed = apiKey.trim()
        prefs.edit().apply {
            if (trimmed.isEmpty()) remove(keyName(provider)) else putString(keyName(provider), trimmed)
        }.apply()
        refreshState()
    }

    fun getApiKey(provider: CloudProviderKind): String =
        prefs.getString(keyName(provider), "")?.trim().orEmpty()

    fun saveBackendToken(token: String) {
        val trimmed = token.trim()
        prefs.edit().apply {
            if (trimmed.isEmpty()) remove("backend_bearer_token") else putString("backend_bearer_token", trimmed)
        }.apply()
    }

    fun getBackendToken(): String =
        prefs.getString("backend_bearer_token", "")?.trim().orEmpty()

    fun maskKey(raw: String): String {
        if (raw.isBlank()) return "Not configured"
        if (raw.length <= 8) return "••••••••"
        return "${raw.take(4)}••••${raw.takeLast(4)}"
    }

    fun clearAll() {
        prefs.edit().clear().apply()
        _configuredProviders.value = emptySet()
    }

    private fun keyName(provider: CloudProviderKind) = "api_key_${provider.name.lowercase()}"
}
