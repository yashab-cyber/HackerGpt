package com.novadroid.featuresettings

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.novadroid.core.common.AppResult
import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.core.model.ActionType
import com.novadroid.core.model.PriorityLevel
import com.novadroid.core.model.ProjectItem
import com.novadroid.core.model.ProjectTaskItem
import com.novadroid.core.model.ProposedAction
import com.novadroid.automation.AutomationEngine
import com.novadroid.database.ProjectDao
import com.novadroid.database.ProjectEntity
import com.novadroid.database.ProjectTaskEntity
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.util.UUID
import javax.inject.Inject

data class ProjectManagerUiState(
    val projects: List<ProjectItem> = emptyList(),
    val tasksByProject: Map<String, List<ProjectTaskItem>> = emptyMap(),
    val statusMessage: String? = null
)

@HiltViewModel
class ProjectManagerViewModel @Inject constructor(
    private val projectDao: ProjectDao,
    private val automationEngine: AutomationEngine
) : ViewModel() {

    private val statusMessage = MutableStateFlow<String?>(null)

    val uiState: StateFlow<ProjectManagerUiState> = combine(
        projectDao.observeProjects(),
        projectDao.observeTasks(),
        statusMessage
    ) { projects, tasks, msg ->
        val domainProjects = projects.map {
            ProjectItem(
                id = it.id,
                name = it.name,
                description = it.description,
                status = it.status,
                priority = runCatching { PriorityLevel.valueOf(it.priority) }.getOrDefault(PriorityLevel.MEDIUM),
                createdAt = it.createdAt
            )
        }
        val grouped = tasks.map {
            ProjectTaskItem(
                id = it.id,
                projectId = it.projectId,
                title = it.title,
                notes = it.notes,
                completed = it.completed,
                priority = runCatching { PriorityLevel.valueOf(it.priority) }.getOrDefault(PriorityLevel.MEDIUM),
                dueAt = it.dueAt,
                reminderEnabled = it.reminderEnabled,
                createdAt = it.createdAt
            )
        }.groupBy { it.projectId }

        ProjectManagerUiState(
            projects = domainProjects,
            tasksByProject = grouped,
            statusMessage = msg
        )
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), ProjectManagerUiState())

    fun createProject(name: String, description: String, priority: PriorityLevel) {
        if (name.isBlank()) return
        viewModelScope.launch {
            projectDao.upsertProject(
                ProjectEntity(
                    id = UUID.randomUUID().toString(),
                    name = name.trim(),
                    description = description.trim(),
                    status = "active",
                    priority = priority.name,
                    createdAt = System.currentTimeMillis()
                )
            )
            statusMessage.value = "Created project '${name.trim()}'"
        }
    }

    fun addTask(projectId: String, title: String, reminderMinutes: Int?) {
        if (title.isBlank()) return
        viewModelScope.launch {
            val task = ProjectTaskEntity(
                id = UUID.randomUUID().toString(),
                projectId = projectId,
                title = title.trim(),
                notes = "",
                completed = false,
                priority = PriorityLevel.MEDIUM.name,
                dueAt = reminderMinutes?.let { System.currentTimeMillis() + it * 60_000L },
                reminderEnabled = reminderMinutes != null,
                createdAt = System.currentTimeMillis()
            )
            projectDao.upsertTask(task)
            if (reminderMinutes != null) {
                val res = automationEngine.executeAction(
                    ProposedAction(
                        id = UUID.randomUUID().toString(),
                        actionType = ActionType.CREATE_REMINDER,
                        label = "Schedule task reminder",
                        target = title.trim(),
                        params = mapOf("title" to title.trim(), "delay_minutes" to reminderMinutes.toString()),
                        riskLevel = ActionRiskLevel.LOW,
                        requiresConfirmation = false
                    ),
                    confirmedByUser = true
                )
                if (res is AppResult.Success) {
                    statusMessage.value = res.data
                }
            }
        }
    }

    fun toggleTaskCompleted(task: ProjectTaskItem) {
        viewModelScope.launch {
            projectDao.updateTask(
                ProjectTaskEntity(
                    id = task.id,
                    projectId = task.projectId,
                    title = task.title,
                    notes = task.notes,
                    completed = !task.completed,
                    priority = task.priority.name,
                    dueAt = task.dueAt,
                    reminderEnabled = task.reminderEnabled,
                    createdAt = task.createdAt
                )
            )
        }
    }

    fun deleteProject(projectId: String) {
        viewModelScope.launch { projectDao.deleteProject(projectId) }
    }

    fun deleteTask(taskId: String) {
        viewModelScope.launch { projectDao.deleteTask(taskId) }
    }

    fun clearStatus() {
        statusMessage.value = null
    }
}
