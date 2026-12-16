package com.novadroid.app

import android.app.Application
import com.novadroid.localmodels.LocalModelRegistry
import dagger.hilt.android.HiltAndroidApp
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltAndroidApp
class NovaDroidApp : Application() {

    @Inject
    lateinit var localModelRegistry: LocalModelRegistry

    private val appScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    override fun onCreate() {
        super.onCreate()
        appScope.launch {
            localModelRegistry.ensureSeeded()
        }
    }
}
