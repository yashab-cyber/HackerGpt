package com.novadroid.memory

import org.junit.Assert.assertTrue
import org.junit.Test

class EmbeddingEngineTest {
    private val engine = EmbeddingEngine()

    @Test
    fun semanticSimilarityScoresRelatedTextHigherThanUnrelatedText() {
        val queryVec = engine.embed("Kubernetes deployment meeting for Project Atlas")
        val relatedVec = engine.embed("Project Atlas Kubernetes cluster rollout on Friday")
        val unrelatedVec = engine.embed("Chocolate chip cookie baking recipe with butter")

        val simRelated = engine.cosineSimilarity(queryVec, relatedVec)
        val simUnrelated = engine.cosineSimilarity(queryVec, unrelatedVec)
        assertTrue("Expected related ($simRelated) > unrelated ($simUnrelated)", simRelated > simUnrelated)
    }
}
