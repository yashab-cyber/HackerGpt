package com.novadroid.core

import com.novadroid.core.common.TextUtils
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class TextUtilsTest {
    @Test
    fun extractsUrlsEmailsDatesAndAmounts() {
        val sample = "Invoice from billing@acme.io due Dec 15 for $450.00 at https://acme.io/pay"
        assertEquals(listOf("https://acme.io/pay"), TextUtils.extractUrls(sample))
        assertEquals(listOf("billing@acme.io"), TextUtils.extractEmails(sample))
        assertEquals(listOf("Dec 15"), TextUtils.extractDates(sample))
        assertEquals(listOf("$450.00"), TextUtils.extractAmounts(sample))
        assertTrue(TextUtils.estimateTokens(sample) >= 10)
    }
}
