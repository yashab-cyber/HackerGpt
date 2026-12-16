package com.novadroid.database

import android.content.Context
import androidx.room.Room
import com.novadroid.security.SecureCredentialStore
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import java.io.File
import javax.inject.Inject
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
object DatabaseModule {

    @Provides
    @Singleton
    fun provideNovaDatabase(@ApplicationContext context: Context): NovaDatabase =
        Room.databaseBuilder(context, NovaDatabase::class.java, "novadroid.db")
            .fallbackToDestructiveMigration()
            .build()

    @Provides
    fun provideMemoryDao(db: NovaDatabase): MemoryDao = db.memoryDao()

    @Provides
    fun provideKnowledgeGraphDao(db: NovaDatabase): KnowledgeGraphDao = db.knowledgeGraphDao()

    @Provides
    fun provideChatDao(db: NovaDatabase): ChatDao = db.chatDao()

    @Provides
    fun provideScreenSnapshotDao(db: NovaDatabase): ScreenSnapshotDao = db.screenSnapshotDao()

    @Provides
    fun provideProjectDao(db: NovaDatabase): ProjectDao = db.projectDao()

    @Provides
    fun provideAuditDao(db: NovaDatabase): AuditDao = db.auditDao()

    @Provides
    fun provideUsageMetricDao(db: NovaDatabase): UsageMetricDao = db.usageMetricDao()

    @Provides
    fun provideModelRegistryDao(db: NovaDatabase): ModelRegistryDao = db.modelRegistryDao()
}

@Singleton
class LocalDataWiper @Inject constructor(
    @ApplicationContext private val context: Context,
    private val database: NovaDatabase,
    private val preferencesDataStore: NovaPreferencesDataStore,
    private val credentialStore: SecureCredentialStore
) {
    suspend fun wipeAllLocalData() {
        database.memoryDao().clearAll()
        database.knowledgeGraphDao().clearEdges()
        database.knowledgeGraphDao().clearNodes()
        database.chatDao().clearAll()
        database.screenSnapshotDao().clearAll()
        database.projectDao().clearTasks()
        database.projectDao().clearProjects()
        database.auditDao().clearAll()
        database.usageMetricDao().clearAll()

        credentialStore.clearAll()
        preferencesDataStore.clearAll()

        File(context.filesDir, "models").deleteRecursively()
        File(context.cacheDir, "screen_captures").deleteRecursively()
    }
}
