package com.novadroid.database

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Update
import kotlinx.coroutines.flow.Flow

@Dao
interface MemoryDao {
    @Query("SELECT * FROM memories ORDER BY pinned DESC, updatedAt DESC")
    fun observeAll(): Flow<List<MemoryEntity>>

    @Query("SELECT * FROM memories ORDER BY pinned DESC, updatedAt DESC")
    suspend fun getAll(): List<MemoryEntity>

    @Query("SELECT * FROM memories WHERE id = :id LIMIT 1")
    suspend fun getById(id: String): MemoryEntity?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(entity: MemoryEntity)

    @Query("DELETE FROM memories WHERE id = :id")
    suspend fun deleteById(id: String)

    @Query("DELETE FROM memories WHERE layer = 'SHORT_TERM' AND expiresAt IS NOT NULL AND expiresAt < :now")
    suspend fun pruneExpiredShortTerm(now: Long)

    @Query("DELETE FROM memories")
    suspend fun clearAll()
}

@Dao
interface KnowledgeGraphDao {
    @Query("SELECT * FROM knowledge_nodes")
    fun observeNodes(): Flow<List<KnowledgeNodeEntity>>

    @Query("SELECT * FROM knowledge_edges")
    fun observeEdges(): Flow<List<KnowledgeEdgeEntity>>

    @Query("SELECT * FROM knowledge_nodes")
    suspend fun getAllNodes(): List<KnowledgeNodeEntity>

    @Query("SELECT * FROM knowledge_edges")
    suspend fun getAllEdges(): List<KnowledgeEdgeEntity>

    @Query("SELECT * FROM knowledge_nodes WHERE LOWER(label) = LOWER(:label) AND nodeType = :type LIMIT 1")
    suspend fun findNode(label: String, type: String): KnowledgeNodeEntity?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertNode(node: KnowledgeNodeEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertEdge(edge: KnowledgeEdgeEntity)

    @Query("DELETE FROM knowledge_edges")
    suspend fun clearEdges()

    @Query("DELETE FROM knowledge_nodes")
    suspend fun clearNodes()
}

@Dao
interface ChatDao {
    @Query("SELECT * FROM chat_messages WHERE conversationId = :conversationId ORDER BY timestamp ASC")
    fun observeMessages(conversationId: String): Flow<List<ChatMessageEntity>>

    @Query("SELECT * FROM chat_messages ORDER BY timestamp DESC LIMIT :limit")
    suspend fun getRecentMessages(limit: Int): List<ChatMessageEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(message: ChatMessageEntity)

    @Query("DELETE FROM chat_messages WHERE conversationId = :conversationId")
    suspend fun deleteConversation(conversationId: String)

    @Query("DELETE FROM chat_messages")
    suspend fun clearAll()
}

@Dao
interface ScreenSnapshotDao {
    @Query("SELECT * FROM screen_snapshots ORDER BY capturedAt DESC")
    fun observeAll(): Flow<List<ScreenSnapshotEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(snapshot: ScreenSnapshotEntity)

    @Query("DELETE FROM screen_snapshots WHERE id = :id")
    suspend fun deleteById(id: String)

    @Query("DELETE FROM screen_snapshots")
    suspend fun clearAll()
}

@Dao
interface ProjectDao {
    @Query("SELECT * FROM projects ORDER BY createdAt DESC")
    fun observeProjects(): Flow<List<ProjectEntity>>

    @Query("SELECT * FROM project_tasks ORDER BY completed ASC, createdAt ASC")
    fun observeTasks(): Flow<List<ProjectTaskEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertProject(project: ProjectEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertTask(task: ProjectTaskEntity)

    @Update
    suspend fun updateTask(task: ProjectTaskEntity)

    @Query("DELETE FROM projects WHERE id = :id")
    suspend fun deleteProject(id: String)

    @Query("DELETE FROM project_tasks WHERE id = :id")
    suspend fun deleteTask(id: String)

    @Query("DELETE FROM project_tasks")
    suspend fun clearTasks()

    @Query("DELETE FROM projects")
    suspend fun clearProjects()
}

@Dao
interface AuditDao {
    @Query("SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT 200")
    fun observeLogs(): Flow<List<AuditLogEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(entry: AuditLogEntity)

    @Query("DELETE FROM audit_logs")
    suspend fun clearAll()
}

@Dao
interface UsageMetricDao {
    @Query("SELECT * FROM usage_metrics ORDER BY timestamp DESC LIMIT 300")
    fun observeMetrics(): Flow<List<UsageMetricEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(entry: UsageMetricEntity)

    @Query("DELETE FROM usage_metrics")
    suspend fun clearAll()
}

@Dao
interface ModelRegistryDao {
    @Query("SELECT * FROM local_models ORDER BY isLocal DESC, displayName ASC")
    fun observeModels(): Flow<List<LocalModelEntity>>

    @Query("SELECT * FROM local_models")
    suspend fun getAll(): List<LocalModelEntity>

    @Query("SELECT * FROM local_models WHERE id = :id LIMIT 1")
    suspend fun getById(id: String): LocalModelEntity?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertAll(models: List<LocalModelEntity>)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(model: LocalModelEntity)

    @Query("UPDATE local_models SET isActive = (id = :activeId) WHERE isLocal = :isLocal")
    suspend fun setActiveForKind(activeId: String, isLocal: Boolean)

    @Query("DELETE FROM local_models")
    suspend fun clearAll()
}
