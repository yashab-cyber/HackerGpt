package com.novadroid.automation

import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

data class NotificationDigestItem(
    val key: String,
    val packageName: String,
    val title: String,
    val text: String,
    val postedAt: Long
)

class NovaNotificationListenerService : NotificationListenerService() {

    override fun onListenerConnected() {
        super.onListenerConnected()
        instance = this
        refreshNotifications()
    }

    override fun onListenerDisconnected() {
        if (instance === this) instance = null
        _activeNotifications.value = emptyList()
        super.onListenerDisconnected()
    }

    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        refreshNotifications()
    }

    override fun onNotificationRemoved(sbn: StatusBarNotification?) {
        refreshNotifications()
    }

    fun refreshNotifications() {
        val list = runCatching {
            activeNotifications.orEmpty()
                .filter { it.packageName != packageName }
                .map { sbn ->
                    val extras = sbn.notification.extras
                    NotificationDigestItem(
                        key = sbn.key,
                        packageName = sbn.packageName,
                        title = extras.getCharSequence("android.title")?.toString().orEmpty(),
                        text = extras.getCharSequence("android.text")?.toString().orEmpty(),
                        postedAt = sbn.postTime
                    )
                }
        }.getOrDefault(emptyList())
        _activeNotifications.value = list
    }

    fun dismissByKey(key: String): Boolean {
        return runCatching {
            cancelNotification(key)
            refreshNotifications()
            true
        }.getOrDefault(false)
    }

    companion object {
        @Volatile
        var instance: NovaNotificationListenerService? = null
            private set

        private val _activeNotifications = MutableStateFlow<List<NotificationDigestItem>>(emptyList())
        val activeNotificationsFlow: StateFlow<List<NotificationDigestItem>> = _activeNotifications.asStateFlow()
    }
}
