package com.novadroid.security

import javax.inject.Inject
import javax.inject.Singleton

/**
 * Enforces explicit user consent and sensitive-package exclusions across screen capture and AI routing.
 */
@Singleton
class PrivacyPolicyGuard @Inject constructor() {

    private val defaultSensitiveKeywords = setOf(
        "1password", "bitwarden", "keepass", "lastpass", "dashlane",
        "authenticator", "wallet", "bank", "paypal", "venmo", "incognito"
    )

    fun isPackageExcluded(packageName: String, userExcludedPackages: Set<String>): Boolean {
        val normalized = packageName.trim().lowercase()
        if (normalized.isEmpty()) return false
        if (userExcludedPackages.any { it.trim().equals(normalized, ignoreCase = true) }) {
            return true
        }
        return defaultSensitiveKeywords.any { normalized.contains(it) }
    }

    fun canProcessScreenContent(
        explicitConsentGranted: Boolean,
        packageName: String,
        userExcludedPackages: Set<String>
    ): Boolean {
        if (!explicitConsentGranted) return false
        return !isPackageExcluded(packageName, userExcludedPackages)
    }

    fun canSendScreenContentToCloud(
        allowCloudScreenUpload: Boolean,
        offlineMode: Boolean,
        privacySensitive: Boolean
    ): Boolean = allowCloudScreenUpload && !offlineMode && !privacySensitive
}
