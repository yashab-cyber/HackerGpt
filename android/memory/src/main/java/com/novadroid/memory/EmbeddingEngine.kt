package com.novadroid.memory

import java.security.MessageDigest
import javax.inject.Inject
import javax.inject.Singleton
import kotlin.math.sqrt

@Singleton
class EmbeddingEngine @Inject constructor() {

    private val dim = 128
    private val tokenRegex = Regex("[a-z0-9_]+")
    private val stopwords = setOf(
        "the", "a", "an", "and", "or", "is", "are", "was", "were", "to", "of",
        "in", "on", "for", "with", "at", "by", "from", "this", "that", "it",
        "be", "as", "my", "your", "me", "i", "you", "we", "they", "what", "how"
    )

    fun tokenize(text: String): List<String> {
        val raw = tokenRegex.findAll(text.lowercase()).map { it.value }.toList()
        val filtered = raw.filter { it.length > 1 && it !in stopwords }
        return filtered.ifEmpty { raw }
    }

    fun embed(text: String): List<Float> {
        val vec = FloatArray(dim)
        val tokens = tokenize(text)
        if (tokens.isEmpty()) return vec.toList()

        val md = MessageDigest.getInstance("SHA-256")
        fun accumulate(feature: String, weight: Float) {
            val digest = md.digest(feature.toByteArray(Charsets.UTF_8))
            val bucket = ((digest[0].toInt() and 0xFF) or ((digest[1].toInt() and 0xFF) shl 8)) % dim
            val sign = if ((digest[2].toInt() and 1) == 0) 1f else -1f
            vec[bucket] += sign * weight
        }

        for (i in tokens.indices) {
            val tok = tokens[i]
            accumulate("w:$tok", 2.0f)
            if (i + 1 < tokens.size) {
                accumulate("b:${tok}_${tokens[i + 1]}", 1.4f)
            }
            val padded = "^$tok$"
            for (c in 0..(padded.length - 3)) {
                accumulate("c:${padded.substring(c, c + 3)}", 0.45f)
            }
        }

        var sumSq = 0.0
        for (v in vec) sumSq += v * v
        val norm = sqrt(sumSq).toFloat()
        if (norm == 0f) return vec.toList()
        return vec.map { it / norm }
    }

    fun cosineSimilarity(a: List<Float>, b: List<Float>): Float {
        if (a.isEmpty() || b.isEmpty() || a.size != b.size) return 0f
        var dot = 0f
        var normA = 0f
        var normB = 0f
        for (i in a.indices) {
            dot += a[i] * b[i]
            normA += a[i] * a[i]
            normB += b[i] * b[i]
        }
        val denom = sqrt(normA) * sqrt(normB)
        return if (denom == 0f) 0f else (dot / denom).coerceIn(0f, 1f)
    }

    fun lexicalOverlap(queryTokens: List<String>, candidateText: String): Float {
        val qSet = queryTokens.toSet()
        if (qSet.isEmpty()) return 0f
        val cSet = tokenize(candidateText).toSet()
        if (cSet.isEmpty()) return 0f
        return qSet.intersect(cSet).size.toFloat() / qSet.size.toFloat()
    }
}
