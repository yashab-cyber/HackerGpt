package com.novadroid.database

import androidx.room.Database
import androidx.room.RoomDatabase

@Database(
    entities = [
        MemoryEntity::class,
        KnowledgeNodeEntity::class,
        KnowledgeEdgeEntity::class,
        ChatMessageEntity::class,
        ScreenSnapshotEntity::class,
        ProjectEntity::class,
        ProjectTaskEntity::class,
        AuditLogEntity::class,
        UsageMetricEntity::class,
        LocalModelEntity::class
    ],
    version = 1,
    exportSchema = false
)
abstract class NovaDatabase : RoomDatabase() {
    abstract fun memoryDao(): MemoryDao
    abstract fun knowledgeGraphDao(): KnowledgeGraphDao
    abstract fun chatDao(): ChatDao
    abstract fun screenSnapshotDao(): ScreenSnapshotDao
    abstract fun projectDao(): ProjectDao
    abstract fun auditDao(): AuditDao
    abstract fun usageMetricDao(): UsageMetricDao
    abstract fun modelRegistryDao(): ModelRegistryDao
}
