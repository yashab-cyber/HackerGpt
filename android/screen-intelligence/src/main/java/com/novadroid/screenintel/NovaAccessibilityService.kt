package com.novadroid.screenintel

import android.accessibilityservice.AccessibilityService
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import com.novadroid.core.model.UiElementNode
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

data class EphemeralUiSnapshot(
    val packageName: String = "",
    val elements: List<UiElementNode> = emptyList(),
    val updatedAt: Long = 0L
)

/**
 * Privacy-respecting AccessibilityService:
 * - Never writes screen text to disk automatically.
 * - Never reads password fields (isPassword == true).
 * - Only caches current window hierarchy in RAM when inspection is explicitly armed by the user.
 */
class NovaAccessibilityService : AccessibilityService() {

    override fun onServiceConnected() {
        super.onServiceConnected()
        _serviceRunning.value = true
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (!inspectionArmed.value) return
        val root = rootInActiveWindow ?: return
        val pkg = root.packageName?.toString().orEmpty()
        if (pkg == packageName) return

        val collected = mutableListOf<UiElementNode>()
        traverse(root, collected, maxNodes = 80)
        _latestSnapshot.value = EphemeralUiSnapshot(
            packageName = pkg,
            elements = collected,
            updatedAt = System.currentTimeMillis()
        )
    }

    override fun onInterrupt() {
        _latestSnapshot.value = EphemeralUiSnapshot()
    }

    override fun onDestroy() {
        _serviceRunning.value = false
        _latestSnapshot.value = EphemeralUiSnapshot()
        super.onDestroy()
    }

    private fun traverse(node: AccessibilityNodeInfo, out: MutableList<UiElementNode>, maxNodes: Int) {
        if (out.size >= maxNodes) return
        if (node.isPassword) return // Never inspect password or PIN fields

        val text = node.text?.toString()?.trim().orEmpty()
        val desc = node.contentDescription?.toString()?.trim().orEmpty()
        if (text.isNotEmpty() || desc.isNotEmpty()) {
            out += UiElementNode(
                className = node.className?.toString()?.substringAfterLast('.').orEmpty(),
                text = text,
                contentDescription = desc,
                clickable = node.isClickable
            )
        }
        for (i in 0 until node.childCount) {
            val child = node.getChild(i) ?: continue
            traverse(child, out, maxNodes)
        }
    }

    companion object {
        private val _serviceRunning = MutableStateFlow(false)
        val serviceRunning: StateFlow<Boolean> = _serviceRunning.asStateFlow()

        private val _inspectionArmed = MutableStateFlow(false)
        val inspectionArmed: StateFlow<Boolean> = _inspectionArmed.asStateFlow()

        private val _latestSnapshot = MutableStateFlow(EphemeralUiSnapshot())
        val latestSnapshot: StateFlow<EphemeralUiSnapshot> = _latestSnapshot.asStateFlow()

        fun setInspectionArmed(armed: Boolean) {
            _inspectionArmed.value = armed
            if (!armed) {
                _latestSnapshot.value = EphemeralUiSnapshot()
            }
        }
    }
}
