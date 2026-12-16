package com.novadroid.app

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.novadroid.core.model.RoutingMode
import com.novadroid.database.NovaPreferencesDataStore
import com.novadroid.database.NovaUserPreferences
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class MainViewModel @Inject constructor(
    private val preferencesDataStore: NovaPreferencesDataStore
) : ViewModel() {

    val preferences: StateFlow<NovaUserPreferences> = preferencesDataStore.preferences
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), NovaUserPreferences())

    fun completeOnboarding(selectedMode: RoutingMode) {
        viewModelScope.launch {
            preferencesDataStore.setRoutingMode(selectedMode)
            if (selectedMode == RoutingMode.OFFLINE) {
                preferencesDataStore.setOfflineMode(true)
            }
            preferencesDataStore.setOnboardingCompleted(true)
        }
    }
}
