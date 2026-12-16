package com.novadroid.core.common

import java.security.MessageDigest

object TextUtils {
    private val urlRegex = Regex("""https?://[^\s<>"']+""")
    private val emailRegex = Regex("""[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}""")
    private val dateRegex = Regex(
        """\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2})\b""",
        RegexOption.IGNORE_CASE
    )
    private val amountRegex = Regex("""(?:\$|€|£|USD|INR)\s?\d[\d,]*(?:\.\d{2})?""")

    fun estimateTokens(text: String): Int {
        val words = text.trim().split(Regex("\\s+")).filter { it.isNotBlank() }.size
        return maxOf(1, (words * 4) / 3)
    }

    fun extractUrls(text: String): List<String> =
        urlRegex.findAll(text).map { it.value }.distinct().toList()

    fun extractEmails(text: String): List<String> =
        emailRegex.findAll(text).map { it.value }.distinct().toList()

    fun extractDates(text: String): List<String> =
        dateRegex.findAll(text).map { it.value }.distinct().toList()

    fun extractAmounts(text: String): List<String> =
        amountRegex.findAll(text).map { it.value }.distinct().toList()

    fun sha256Hex(bytes: ByteArray): String {
        val digest = MessageDigest.getInstance("SHA-256").digest(bytes)
        return digest.joinToString("") { "%02x".format(it) }
    }
}
