package com.novadroid.uicomponents

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Shield
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.novadroid.core.model.ActionRiskLevel
import com.novadroid.core.model.KnowledgeGraph
import com.novadroid.core.model.KnowledgeNode
import com.novadroid.core.model.ProposedAction
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

@Composable
fun NovaDroidLogo(
    modifier: Modifier = Modifier,
    size: Dp = 44.dp
) {
    val primary = MaterialTheme.colorScheme.primary
    val secondary = MaterialTheme.colorScheme.secondary
    val tertiary = MaterialTheme.colorScheme.tertiary

    Canvas(modifier = modifier.size(size)) {
        val cx = this.size.width / 2f
        val cy = this.size.height / 2f
        val r = minOf(cx, cy) * 0.88f

        val hex = Path().apply {
            for (i in 0 until 6) {
                val angle = (PI / 3.0) * i - PI / 6.0
                val x = cx + (r * cos(angle)).toFloat()
                val y = cy + (r * sin(angle)).toFloat()
                if (i == 0) moveTo(x, y) else lineTo(x, y)
            }
            close()
        }

        drawPath(
            path = hex,
            brush = Brush.linearGradient(listOf(primary.copy(alpha = 0.25f), secondary.copy(alpha = 0.25f)))
        )
        drawPath(
            path = hex,
            brush = Brush.linearGradient(listOf(primary, secondary)),
            style = Stroke(width = size.toPx() * 0.06f)
        )

        val inner = r * 0.48f
        drawLine(
            color = primary,
            start = Offset(cx - inner * 0.65f, cy + inner * 0.55f),
            end = Offset(cx - inner * 0.65f, cy - inner * 0.55f),
            strokeWidth = size.toPx() * 0.075f,
            cap = StrokeCap.Round
        )
        drawLine(
            color = tertiary,
            start = Offset(cx - inner * 0.65f, cy - inner * 0.55f),
            end = Offset(cx + inner * 0.65f, cy + inner * 0.55f),
            strokeWidth = size.toPx() * 0.075f,
            cap = StrokeCap.Round
        )
        drawLine(
            color = secondary,
            start = Offset(cx + inner * 0.65f, cy + inner * 0.55f),
            end = Offset(cx + inner * 0.65f, cy - inner * 0.55f),
            strokeWidth = size.toPx() * 0.075f,
            cap = StrokeCap.Round
        )
        drawCircle(
            color = tertiary,
            radius = size.toPx() * 0.07f,
            center = Offset(cx, cy)
        )
    }
}

@Composable
fun NeuralPulseOrb(
    active: Boolean,
    isOffline: Boolean,
    modifier: Modifier = Modifier,
    size: Dp = 36.dp
) {
    val transition = rememberInfiniteTransition(label = "orb")
    val pulse by transition.animateFloat(
        initialValue = 0.85f,
        targetValue = 1.15f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = if (active) 650 else 1800, easing = LinearEasing),
            repeatMode = RepeatMode.Reverse
        ),
        label = "pulse"
    )
    val c1 = if (isOffline) NovaColors.AmberWarn else MaterialTheme.colorScheme.primary
    val c2 = if (isOffline) MaterialTheme.colorScheme.tertiary else MaterialTheme.colorScheme.secondary

    Canvas(modifier = modifier.size(size)) {
        val center = Offset(this.size.width / 2f, this.size.height / 2f)
        val baseR = minOf(this.size.width, this.size.height) / 2f
        drawCircle(
            brush = Brush.radialGradient(listOf(c1.copy(alpha = 0.38f), Color.Transparent)),
            radius = baseR * pulse,
            center = center
        )
        drawCircle(
            brush = Brush.linearGradient(listOf(c1, c2)),
            radius = baseR * 0.52f,
            center = center
        )
    }
}

@Composable
fun GlassCard(
    modifier: Modifier = Modifier,
    highlighted: Boolean = false,
    content: @Composable ColumnScope.() -> Unit
) {
    val surface = MaterialTheme.colorScheme.surface
    val variant = MaterialTheme.colorScheme.surfaceVariant
    val borderColor = if (highlighted) {
        MaterialTheme.colorScheme.primary.copy(alpha = 0.55f)
    } else {
        MaterialTheme.colorScheme.outline.copy(alpha = 0.65f)
    }

    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(20.dp),
        border = BorderStroke(1.dp, borderColor),
        colors = CardDefaults.cardColors(containerColor = Color.Transparent),
        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)
    ) {
        Box(
            modifier = Modifier
                .background(
                    Brush.linearGradient(
                        listOf(surface.copy(alpha = 0.94f), variant.copy(alpha = 0.82f))
                    )
                )
                .padding(16.dp)
        ) {
            Column(content = content)
        }
    }
}

@Composable
fun StatusPill(
    label: String,
    color: Color = MaterialTheme.colorScheme.primary,
    modifier: Modifier = Modifier
) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(50),
        color = color.copy(alpha = 0.14f),
        border = BorderStroke(1.dp, color.copy(alpha = 0.45f))
    ) {
        Text(
            text = label,
            color = color,
            style = MaterialTheme.typography.labelMedium,
            fontWeight = FontWeight.SemiBold,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
        )
    }
}

@Composable
fun ActionConfirmationDialog(
    action: ProposedAction,
    onConfirm: () -> Unit,
    onDismiss: () -> Unit
) {
    val riskColor = when (action.riskLevel) {
        ActionRiskLevel.LOW -> MaterialTheme.colorScheme.tertiary
        ActionRiskLevel.MEDIUM -> NovaColors.AmberWarn
        ActionRiskLevel.HIGH, ActionRiskLevel.SENSITIVE -> MaterialTheme.colorScheme.error
    }

    AlertDialog(
        onDismissRequest = onDismiss,
        icon = {
            Icon(
                imageVector = Icons.Outlined.Shield,
                contentDescription = null,
                tint = riskColor
            )
        },
        title = {
            Text(text = "Confirm Android Action", fontWeight = FontWeight.Bold)
        },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    StatusPill(label = action.actionType.name, color = MaterialTheme.colorScheme.primary)
                    StatusPill(label = "RISK: ${action.riskLevel.name}", color = riskColor)
                }
                Text(text = action.label, style = MaterialTheme.typography.titleMedium)
                if (action.target.isNotBlank()) {
                    Text(
                        text = "Target: ${action.target}",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
                if (action.params.isNotEmpty()) {
                    val paramPreview = action.params.entries.joinToString("\n") { "${it.key}: ${it.value.take(80)}" }
                    Surface(
                        shape = RoundedCornerShape(12.dp),
                        color = MaterialTheme.colorScheme.surfaceVariant
                    ) {
                        Text(
                            text = paramPreview,
                            style = MaterialTheme.typography.labelMedium,
                            modifier = Modifier.padding(10.dp)
                        )
                    }
                }
                Spacer(Modifier.height(2.dp))
                Text(
                    text = "NovaDroid never executes device actions silently. Review details above before authorizing.",
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        },
        confirmButton = {
            Button(
                onClick = onConfirm,
                colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.primary)
            ) {
                Text("Authorize & Run")
            }
        },
        dismissButton = {
            OutlinedButton(onClick = onDismiss) {
                Text("Cancel")
            }
        }
    )
}

@Composable
fun KnowledgeGraphCanvas(
    graph: KnowledgeGraph,
    selectedNodeId: String?,
    onSelectNode: (KnowledgeNode) -> Unit,
    modifier: Modifier = Modifier
) {
    val primary = MaterialTheme.colorScheme.primary
    val secondary = MaterialTheme.colorScheme.secondary
    val tertiary = MaterialTheme.colorScheme.tertiary
    val outline = MaterialTheme.colorScheme.outline

    val displayNodes = graph.nodes.take(18)

    Canvas(
        modifier = modifier
            .fillMaxWidth()
            .height(240.dp)
            .pointerInput(displayNodes) {
                detectTapGestures { tap ->
                    if (displayNodes.isEmpty()) return@detectTapGestures
                    val w = size.width.toFloat()
                    val h = size.height.toFloat()
                    val positions = computeNodePositions(displayNodes, w, h)
                    displayNodes.forEachIndexed { idx, node ->
                        val p = positions[idx]
                        if ((p - tap).getDistance() < 42f) {
                            onSelectNode(node)
                            return@detectTapGestures
                        }
                    }
                }
            }
    ) {
        if (displayNodes.isEmpty()) return@Canvas
        val positions = computeNodePositions(displayNodes, size.width, size.height)
        val posMap = displayNodes.mapIndexed { idx, node -> node.id to positions[idx] }.toMap()

        graph.edges.forEach { edge ->
            val src = posMap[edge.sourceNodeId]
            val dst = posMap[edge.targetNodeId]
            if (src != null && dst != null) {
                drawLine(
                    color = outline.copy(alpha = 0.7f),
                    start = src,
                    end = dst,
                    strokeWidth = 2.5f
                )
            }
        }

        displayNodes.forEachIndexed { idx, node ->
            val p = positions[idx]
            val nodeColor = when (node.nodeType.lowercase()) {
                "person" -> secondary
                "project" -> tertiary
                else -> primary
            }
            val selected = node.id == selectedNodeId
            if (selected) {
                drawCircle(color = nodeColor.copy(alpha = 0.25f), radius = 32f, center = p)
            }
            drawCircle(color = nodeColor, radius = if (selected) 20f else 15f, center = p)
        }
    }
}

private fun computeNodePositions(nodes: List<KnowledgeNode>, width: Float, height: Float): List<Offset> {
    val cx = width / 2f
    val cy = height / 2f
    val rx = width * 0.36f
    val ry = height * 0.35f
    return nodes.mapIndexed { index, _ ->
        if (nodes.size == 1) {
            Offset(cx, cy)
        } else {
            val angle = (2.0 * PI * index) / nodes.size
            val ringFactor = if (index % 2 == 0) 1.0f else 0.62f
            Offset(
                x = cx + (rx * ringFactor * cos(angle)).toFloat(),
                y = cy + (ry * ringFactor * sin(angle)).toFloat()
            )
        }
    }
}
