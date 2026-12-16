package com.novadroid.security

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class PrivacyPolicyGuardTest {
    private val guard = PrivacyPolicyGuard()

    @Test
    fun blocksBankingAndExcludedPackagesAndRequiresConsent() {
        assertTrue(guard.isPackageExcluded("com.mybank.mobile", emptySet()))
        assertTrue(guard.isPackageExcluded("com.example.notes", setOf("com.example.notes")))
        assertFalse(guard.canProcessScreenContent(explicitConsentGranted = false, "com.android.chrome", emptySet()))
        assertFalse(guard.canProcessScreenContent(explicitConsentGranted = true, "com.bitwarden.vault", emptySet()))
        assertTrue(guard.canProcessScreenContent(explicitConsentGranted = true, "com.android.chrome", emptySet()))
    }
}
